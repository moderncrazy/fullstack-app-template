"""Deterministic engineering policy checks; no network or deployment side effects."""
import json
import os
import re
import sys
import tomllib
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
STAGES = {"dev", "test", "uat", "main"}
PREDECESSOR = {"test": "dev", "uat": "test", "main": "uat"}
APP = ("backend", "frontend")
SEMVER = re.compile(
    r"(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)"
    r"(?:-((?:0|[1-9]\d*|\d*[A-Za-z-][0-9A-Za-z-]*)(?:\.(?:0|[1-9]\d*|\d*[A-Za-z-][0-9A-Za-z-]*))*))?"
    r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?", re.ASCII
)


def pinned_image(image):
    if not isinstance(image, str):
        return False
    if re.fullmatch(r"[^@\s]+@sha256:[0-9a-f]{64}", image):
        return image.split("@")[0].rsplit("/", 1)[-1].split(":")[-1].lower() != "latest"
    tail = image.rsplit("/", 1)[-1]
    return ":" in tail and bool(re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", tail.split(":", 1)[1])) and tail.split(":", 1)[1].lower() != "latest" and bool(re.search(r"\d", tail.split(":", 1)[1]))


def instructions(source):
    # Normalize continuation lines; only inspect Dockerfile instructions, not
    # comments, arbitrary source text or strings in application code.
    source = re.sub(r"\\\r?\n", " ", source)
    return [(parts[0].upper(), parts[1].strip()) for line in source.splitlines()
            if (parts := line.strip().split(None, 1)) and len(parts) == 2
            and not parts[0].startswith("#")]


def docker_errors(service, source):
    errors = []
    stages = set()
    stage = []
    commands = instructions(source)
    for op, value in commands:
        if op == "FROM":
            fields = value.split()
            image = next((part for part in fields if not part.startswith("--")), "")
            if image.lower() not in stages and image != "scratch" and not pinned_image(image):
                errors.append(f"ENG003: {service} base image must have an explicit non-latest reference")
            if len(fields) >= 3 and fields[-2].lower() == "as":
                stages.add(fields[-1].lower())
            stage = []
        else:
            stage.append((op, value))
    runs = [value for op, value in commands if op == "RUN"]
    # Recognize the supported locked install commands, including BuildKit
    # mount options. Reject alternate mutable install commands in this template.
    if service == "backend":
        locked = any(re.search(r"\buv\s+sync\b", run) and
                     {"--locked", "--no-dev", "--no-install-project"} <= set(run.split())
                     for run in runs)
        mutable = any(re.search(r"\b(?:pip(?:3)?\s+install|uv\s+pip\s+install|uv\s+add)\b", run)
                      or (re.search(r"\buv\s+sync\b", run) and "--locked" not in run.split())
                      for run in runs)
    else:
        locked = any(re.search(r"\bnpm\s+ci(?:\s|$)", run) for run in runs)
        mutable = any(re.search(r"\bnpm\s+(?:install|i|update|add)(?:\s|$)", run) for run in runs)
    if not locked or mutable:
        errors.append(f"ENG004: {service} must install production dependencies from its lock")
    users = [value for op, value in stage if op == "USER"]
    if not users or not non_root(users[-1]):
        errors.append(f"ENG005: {service} final stage requires an explicit non-root user")
    return errors


def non_root(user):
    return (isinstance(user, str) and bool(re.fullmatch(r"[A-Za-z_][\w.-]*|[1-9]\d*(?::[1-9]\d*)?", user))
            and user.lower() != "root")


def volume_parts(volume):
    if isinstance(volume, dict):
        return str(volume.get("source", "")), str(volume.get("target", "")), volume.get("type"), bool(volume.get("read_only"))
    fields = volume.split(":")
    if len(fields) < 2:
        return "", fields[0], None, False
    return fields[0], fields[1], "bind" if fields[0].startswith((".", "/", "$")) else "volume", len(fields) > 2 and "ro" in fields[2].split(",")


def mounts(service):
    return [volume_parts(item) for item in service.get("volumes", [])]


def compose_errors(compose, isolated):
    errors = []
    services = compose.get("services", {})
    required = {"db", "alloy", *APP}
    for name, service in [*services.items(), *isolated.get("services", {}).items()]:
        if "image" in service and not pinned_image(service["image"]):
            errors.append(f"ENG003: {name} Compose image must have an explicit non-latest reference")
        if (service.get("privileged") or service.get("cap_add") or service.get("devices")
                or service.get("network_mode") == "host" or service.get("pid") == "host"
                or service.get("ipc") == "host"
                or any("docker.sock" in src or "docker.sock" in dst or "podman.sock" in src or "podman.sock" in dst
                       for src, dst, _, _ in mounts(service))
                or any("unconfined" in str(option) for option in service.get("security_opt", []))):
            errors.append(f"ENG006: {name} has unsafe Compose permissions or socket mount")
        if name in APP and "user" in service and not non_root(str(service["user"])):
            errors.append(f"ENG005: {name} Compose overrides the non-root runtime user")
    if not required <= services.keys():
        errors.append("ENG007: Compose is missing a required service")
    for name in required & services.keys():
        service = services[name]
        if service.get("container_name") or service.get("restart") != "unless-stopped":
            errors.append(f"ENG007: {name} requires project isolation and default restart policy")
        if name == "alloy":
            if service.get("ports"):
                errors.append("ENG007: Alloy must remain internal by default")
            continue
        ports = service.get("ports", [])
        expected = {
            "db": "$"+"{COMPOSE_PORT_PREFIX:-}$"+"{POSTGRES_PORT:-5432}:5432",
            "backend": "$"+"{COMPOSE_PORT_PREFIX:-}$"+"{BACKEND_PORT:-8000}:$"+"{BACKEND_INTERNAL_PORT:-8000}",
            "frontend": "$"+"{COMPOSE_PORT_PREFIX:-}$"+"{FRONTEND_PORT:-3000}:$"+"{FRONTEND_INTERNAL_PORT:-3000}",
        }[name]
        health = service.get("healthcheck", {})
        test = health.get("test", [])
        if ports != [expected] or health.get("disable") or not test or test[0] == "NONE":
            errors.append(f"ENG007: {name} requires configurable default port and health check")
        elif name == "db" and "pg_isready" not in " ".join(test):
            errors.append("ENG007: db must use pg_isready")
        elif name in APP and "/health" not in " ".join(test):
            errors.append(f"ENG007: {name} must use /health")
        depends = service.get("depends_on", {})
        if name in APP and (service.get("stop_grace_period") != "40s"
                            or isinstance(depends, dict) and any(isinstance(item, dict) and item.get("condition") == "service_healthy" for item in depends.values())):
            errors.append(f"ENG007: {name} must start without blocking on dependency health")
    targets = {
        "db": ("./pgdata", "/var/lib/postgresql/data", "VERIFY_PGDATA"),
        "backend": ("./backend/logs", "/app/logs", "VERIFY_BACKEND_LOGS"),
        "frontend": ("./frontend/logs", "/app/logs", "VERIFY_FRONTEND_LOGS"),
    }
    test_services = isolated.get("services", {})
    for name, (source, target, variable) in targets.items():
        actual = [item for item in mounts(services.get(name, {})) if item[1] == target]
        if actual != [(source, target, "bind", False)]:
            errors.append(f"ENG008: {name} requires its dedicated persistent bind mount")
        overrides = [item for item in mounts(test_services.get(name, {})) if item[1] == target]
        if (len(overrides) != 1 or overrides[0][2:] != ("bind", False)
                or not re.fullmatch(r"\$\{" + variable + r":\?[^}]+\}", overrides[0][0])):
            errors.append(f"ENG009: {name} CI must override the daily bind mount with a required isolated path")
    for name in required | set(test_services):
        if test_services.get(name, {}).get("restart") != "no":
            errors.append(f"ENG009: {name} CI must disable automatic restart")
    for name in APP:
        service = services.get(name, {})
        if service.get("logging", {}).get("driver") != "local" or service.get("logging", {}).get("options") != {"max-size": "20m", "max-file": "5"}:
            errors.append(f"ENG008: {name} requires bounded container stdout logging")
    return errors


def ignore_errors(gitignore, dockerignore):
    # Check effective declared exclusions for the template's supported rules.
    # Runtime image inspection independently verifies the resulting contents.
    errors = []
    for source, name, required in (
        (gitignore, ".gitignore", {"pgdata/", "logs/", ".env", ".env.*"}),
        (dockerignore, ".dockerignore", {"**/pgdata", "**/logs", "**/.env", "**/.env.*", ".git", "**/coverage"}),
    ):
        lines = [line.strip() for line in source.splitlines() if line.strip() and not line.startswith("#")]
        if not required <= set(lines):
            errors.append(f"ENG008: {name} missing required persistent/secret exclusions")
        if any(line.startswith("!") and line not in ("!.env.example", "!**/.env.example") for line in lines):
            errors.append(f"ENG008: {name} contains unreviewed exclusion overrides")
    return errors


def version_errors(backend, frontend):
    return [f"ENG010: {name} manifest version is not SemVer" for name, value in
            (("backend", backend), ("frontend", frontend))
            if not isinstance(value, str) or not SEMVER.fullmatch(value)]


def direction_errors(base, head, same_repository):
    if base not in STAGES:
        return ["ENG011: PR target is not a supported stage"]
    if base == "dev":
        valid = same_repository and head not in STAGES and bool(re.fullmatch(r"(?:feat|fix|docs|refactor|perf|test|build|ci|chore|style|revert)/[a-z0-9]+(?:-[a-z0-9]+)*", head))
    else:
        valid = same_repository and head == PREDECESSOR[base]
    return [] if valid else ["ENG011: invalid PR direction; exceptional promotion requires independent trusted authorization"]


def event_errors(environment):
    event_name = environment.get("GITHUB_EVENT_NAME")
    if not event_name:
        return []  # Local static check cannot infer promotion authorization.
    if event_name not in ("pull_request", "push", "workflow_dispatch"):
        return ["ENG011: unsupported CI event"]
    if event_name != "pull_request":
        return []
    event = json.loads(Path(environment["GITHUB_EVENT_PATH"]).read_text())
    pr = event["pull_request"]
    return direction_errors(pr["base"]["ref"], pr["head"]["ref"],
                            pr["base"]["repo"]["full_name"] == pr["head"]["repo"]["full_name"])


def workflow_errors(workflow):
    errors = []
    triggers = workflow.get("on", workflow.get(True, {}))
    for event in ("push", "pull_request"):
        configuration = triggers.get(event, {})
        if not isinstance(configuration, dict) or set(configuration.get("branches", [])) != STAGES or any(key in configuration for key in ("paths", "paths-ignore", "branches-ignore", "types")):
            errors.append(f"ENG012: {event} must cover every stage without path/event filtering")
    if "workflow_dispatch" not in triggers:
        errors.append("ENG012: manual verification trigger missing")
    # This is the transitional full-verification workflow; later DAG changes
    # must replace this rule with validation of its required job graph.
    job = workflow.get("jobs", {}).get("verify", {})
    steps = job.get("steps", [])
    for command in ("make init", "make security-check", "make verify"):
        matches = [step for step in steps if step.get("run", "").strip() == command]
        if not any(not step.get("if") and not step.get("continue-on-error") for step in matches):
            errors.append(f"ENG012: required unconditional CI step missing: {command}")
    verify = next((step for step in steps if step.get("run", "").strip() == "make verify"), {})
    if str(verify.get("env", {}).get("SCAN_IMAGES")) != "1":
        errors.append("ENG012: full CI must scan the verified images")
    if job.get("if") or job.get("continue-on-error"):
        errors.append("ENG012: required verification job cannot be conditional or fail-open")
    return errors


def check(root, environment):
    def read(path):
        return (root / path).read_text(encoding="utf-8")
    errors = []
    for service in APP:
        errors.extend(docker_errors(service, read(service + "/Dockerfile")))
    errors.extend(compose_errors(yaml.safe_load(read("compose.yaml")), yaml.safe_load(read("tests/e2e/compose.yaml"))))
    errors.extend(ignore_errors(read(".gitignore"), read(".dockerignore")))
    errors.extend(version_errors(tomllib.loads(read("backend/pyproject.toml"))["project"].get("version"),
                                 json.loads(read("frontend/package.json")).get("version")))
    errors.extend(event_errors(environment))
    errors.extend(workflow_errors(yaml.safe_load(read(".github/workflows/verify.yml"))))
    return errors


def main():
    try:
        errors = check(ROOT, os.environ)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, yaml.YAMLError) as exc:
        print(f"Engineering gate: invalid or unavailable input ({type(exc).__name__})", file=sys.stderr)
        return 1
    for error in errors:
        print(error, file=sys.stderr)
    if not errors:
        print("ENG003–012: engineering declarations and applicable CI direction passed")
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
