"""Deterministic engineering policy checks; no network or deployment side effects."""
import json
import os
import re
import sys
import tomllib
from pathlib import Path

import yaml

if __package__:
    from .engineering_images import APP, docker_errors, pinned_image
    from .engineering_compose import compose_errors
else:
    from engineering_images import APP, docker_errors, pinned_image
    from engineering_compose import compose_errors

ROOT = Path(__file__).resolve().parents[2]
STAGES = {"dev", "test", "uat", "main"}
PREDECESSOR = {"test": "dev", "uat": "test", "main": "uat"}
SEMVER = re.compile(
    r"(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)"
    r"(?:-((?:0|[1-9]\d*|\d*[A-Za-z-][0-9A-Za-z-]*)(?:\.(?:0|[1-9]\d*|\d*[A-Za-z-][0-9A-Za-z-]*))*))?"
    r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?", re.ASCII
)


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
        valid = same_repository and head not in STAGES and bool(re.fullmatch(r"(?:feat|fix|docs|refactor|perf|test|build|ci|chore|style|revert|iteration)/[a-z0-9]+(?:-[a-z0-9]+)*", head))
    else:
        valid = same_repository and head == PREDECESSOR[base]
    if valid:
        return []
    return ["ENG011: invalid PR direction; exceptional promotion requires independent trusted authorization"]


def gitlab_event_errors(environment):
    if environment.get("CI_PIPELINE_SOURCE") != "merge_request_event":
        return []
    source = environment.get("CI_MERGE_REQUEST_SOURCE_PROJECT_ID")
    target = environment.get("CI_MERGE_REQUEST_PROJECT_ID")
    return direction_errors(environment.get("CI_MERGE_REQUEST_TARGET_BRANCH_NAME", ""),
                            environment.get("CI_MERGE_REQUEST_SOURCE_BRANCH_NAME", ""),
                            bool(source and target and source == target))


def event_errors(environment):
    if environment.get("GITLAB_CI") == "true":
        return gitlab_event_errors(environment)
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


def trigger_errors(triggers):
    errors = []
    for event in ("push", "pull_request"):
        configuration = triggers.get(event, {})
        if not isinstance(configuration, dict) or set(configuration.get("branches", [])) != STAGES or any(key in configuration for key in ("paths", "paths-ignore", "branches-ignore", "types")):
            errors.append(f"ENG012: {event} must cover every stage without path/event filtering")
    if "workflow_dispatch" not in triggers:
        errors.append("ENG012: manual verification trigger missing")
    return errors


def required_step(steps, command):
    for step in steps:
        if step.get("run", "").strip() != command:
            continue
        if not step.get("if") and not step.get("continue-on-error"):
            return step
    return {}


def verification_job_errors(name, job, commands):
    errors = []
    if job.get("if") or job.get("continue-on-error") or job.get("needs"):
        errors.append(f"ENG012: {name} must run independently and fail closed")
    steps = job.get("steps", [])
    for command in commands:
        if not required_step(steps, command):
            errors.append(f"ENG012: {name} missing required step: {command}")
    return errors


def aggregate_errors(job, required):
    errors = []
    if set(job.get("needs", [])) != required or job.get("if") != "always()" or job.get("continue-on-error"):
        errors.append("ENG012: verify must aggregate every required job even on failure")
    step = required_step(job.get("steps", []), "python3 scripts/ci/quality_gate.py")
    expected = "$"+"{{ toJSON(needs) }}"
    if step.get("env", {}).get("NEEDS_JSON") != expected:
        errors.append("ENG012: verify must use actual job results")
    return errors


def workflow_errors(workflow):
    errors = trigger_errors(workflow.get("on", workflow.get(True, {})))
    jobs = workflow.get("jobs", {})
    required = {
        "quality": ("make init", "python3 -m scripts.ci.execute quality"),
        "application": ("make init", "python3 -m scripts.ci.execute application"),
        "security": ("python3 -m scripts.ci.execute security",),
        "integration": ("make init", "python3 -m scripts.ci.execute integration"),
    }
    for name, commands in required.items():
        errors.extend(verification_job_errors(name, jobs.get(name, {}), commands))
    step = required_step(jobs.get("verify", {}).get("steps", []), 'python3 -m scripts.ci.execution_evidence > "$RUNNER_TEMP/ci-verification.json"')
    expected = "$"+"{{ toJSON(needs) }}"
    if step.get("env", {}).get("NEEDS_JSON") != expected:
        errors.append("ENG012: verify must reconcile actual suite evidence and job results")
    errors.extend(aggregate_errors(jobs.get("verify", {}), set(required)))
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
