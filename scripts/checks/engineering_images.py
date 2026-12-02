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


def base_image_errors(service, commands):
    errors = []
    stages = set()
    for op, value in commands:
        if op != "FROM":
            continue
        fields = value.split()
        image = next((part for part in fields if not part.startswith("--")), "")
        if image.lower() not in stages and image != "scratch" and not pinned_image(image):
            errors.append(f"ENG003: {service} base image must have an explicit non-latest reference")
        if len(fields) >= 3 and fields[-2].lower() == "as":
            stages.add(fields[-1].lower())
    return errors


def backend_locked(runs):
    locked = any(re.search(r"\buv\s+sync\b", run) and
                 {"--locked", "--no-dev", "--no-install-project"} <= set(run.split())
                 for run in runs)
    mutable = any(re.search(r"\b(?:pip(?:3)?\s+install|uv\s+pip\s+install|uv\s+add)\b", run)
                  or (re.search(r"\buv\s+sync\b", run) and "--locked" not in run.split())
                  for run in runs)
    return locked and not mutable


def frontend_locked(runs):
    locked = any(re.search(r"\bnpm\s+ci(?:\s|$)", run) for run in runs)
    mutable = any(re.search(r"\bnpm\s+(?:install|i|update|add)(?:\s|$)", run) for run in runs)
    return locked and not mutable


def dependency_errors(service, commands):
    runs = [value for op, value in commands if op == "RUN"]
    if service == "backend":
        locked = backend_locked(runs)
    else:
        locked = frontend_locked(runs)
    if not locked:
        return [f"ENG004: {service} must install production dependencies from its lock"]
    return []


def runtime_user_errors(service, commands):
    users = []
    for op, value in commands:
        if op == "FROM":
            users = []
        elif op == "USER":
            users.append(value)
    if not users or not non_root(users[-1]):
        return [f"ENG005: {service} final stage requires an explicit non-root user"]
    return []


def docker_errors(service, source):
    commands = instructions(source)
    errors = base_image_errors(service, commands)
    errors.extend(dependency_errors(service, commands))
    errors.extend(runtime_user_errors(service, commands))
    return errors


def non_root(user):
    return (isinstance(user, str) and bool(re.fullmatch(r"[A-Za-z_][\w.-]*|[1-9]\d*(?::[1-9]\d*)?", user))
            and user.lower() != "root")

