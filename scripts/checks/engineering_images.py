"""Docker image declarations and locked dependency policy."""
import re

APP = ("backend", "frontend")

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

