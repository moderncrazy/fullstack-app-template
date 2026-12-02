"""Compose declarations and isolated resource policy."""
import re

if __package__:
    from .engineering_images import APP, non_root, pinned_image
else:
    from engineering_images import APP, non_root, pinned_image

def volume_parts(volume):
    if isinstance(volume, dict):
        return str(volume.get("source", "")), str(volume.get("target", "")), volume.get("type"), bool(volume.get("read_only"))
    fields = volume.split(":")
    if len(fields) < 2:
        return "", fields[0], None, False
    kind = "volume"
    if fields[0].startswith((".", "/", "$")):
        kind = "bind"
    return fields[0], fields[1], kind, len(fields) > 2 and "ro" in fields[2].split(",")


def mounts(service):
    return [volume_parts(item) for item in service.get("volumes", [])]


REQUIRED = {"db", "alloy", *APP}
PORTS = {
    "db": "$"+"{COMPOSE_PORT_PREFIX:-}$"+"{POSTGRES_PORT:-5432}:5432",
    "backend": "$"+"{COMPOSE_PORT_PREFIX:-}$"+"{BACKEND_PORT:-8000}:$"+"{BACKEND_INTERNAL_PORT:-8000}",
    "frontend": "$"+"{COMPOSE_PORT_PREFIX:-}$"+"{FRONTEND_PORT:-3000}:$"+"{FRONTEND_INTERNAL_PORT:-3000}",
}
TARGETS = {
    "db": ("./pgdata", "/var/lib/postgresql/data", "VERIFY_PGDATA"),
    "backend": ("./backend/logs", "/app/logs", "VERIFY_BACKEND_LOGS"),
    "frontend": ("./frontend/logs", "/app/logs", "VERIFY_FRONTEND_LOGS"),
}


def unsafe_mounts(service):
    return any("docker.sock" in src or "docker.sock" in dst or "podman.sock" in src or "podman.sock" in dst
               for src, dst, _, _ in mounts(service))


def unsafe_permissions(service):
    return (service.get("privileged") or service.get("cap_add") or service.get("devices")
            or service.get("network_mode") == "host" or service.get("pid") == "host"
            or service.get("ipc") == "host" or unsafe_mounts(service)
            or any("unconfined" in str(option) for option in service.get("security_opt", [])))


def security_errors(name, service):
    errors = []
    if "image" in service and not pinned_image(service["image"]):
        errors.append(f"ENG003: {name} Compose image must have an explicit non-latest reference")
    if unsafe_permissions(service):
        errors.append(f"ENG006: {name} has unsafe Compose permissions or socket mount")
    if name in APP and "user" in service and not non_root(str(service["user"])):
        errors.append(f"ENG005: {name} Compose overrides the non-root runtime user")
    return errors


def health_errors(name, service):
    health = service.get("healthcheck", {})
    test = health.get("test", [])
    if service.get("ports", []) != [PORTS[name]] or health.get("disable") or not test or test[0] == "NONE":
        return [f"ENG007: {name} requires configurable default port and health check"]
    if name == "db" and "pg_isready" not in " ".join(test):
        return ["ENG007: db must use pg_isready"]
    if name in APP and "/health" not in " ".join(test):
        return [f"ENG007: {name} must use /health"]
    return []


def blocks_on_dependency(service):
    depends = service.get("depends_on", {})
    return isinstance(depends, dict) and any(isinstance(item, dict) and item.get("condition") == "service_healthy"
                                             for item in depends.values())


def service_errors(name, service):
    errors = []
    if service.get("container_name") or service.get("restart") != "unless-stopped":
        errors.append(f"ENG007: {name} requires project isolation and default restart policy")
    if name == "alloy":
        if service.get("ports"):
            errors.append("ENG007: Alloy must remain internal by default")
        return errors
    errors.extend(health_errors(name, service))
    if name in APP and (service.get("stop_grace_period") != "40s" or blocks_on_dependency(service)):
        errors.append(f"ENG007: {name} must start without blocking on dependency health")
    return errors


def persistent_mount_errors(name, service, isolated):
    source, target, variable = TARGETS[name]
    errors = []
    actual = [item for item in mounts(service) if item[1] == target]
    if actual != [(source, target, "bind", False)]:
        errors.append(f"ENG008: {name} requires its dedicated persistent bind mount")
    overrides = [item for item in mounts(isolated) if item[1] == target]
    if (len(overrides) != 1 or overrides[0][2:] != ("bind", False)
            or not re.fullmatch(r"\$\{" + variable + r":\?[^}]+\}", overrides[0][0])):
        errors.append(f"ENG009: {name} CI must override the daily bind mount with a required isolated path")
    return errors


def isolation_errors(services, test_services):
    errors = []
    for name in TARGETS:
        errors.extend(persistent_mount_errors(name, services.get(name, {}), test_services.get(name, {})))
    for name in REQUIRED | set(test_services):
        if test_services.get(name, {}).get("restart") != "no":
            errors.append(f"ENG009: {name} CI must disable automatic restart")
    for name in APP:
        logging = services.get(name, {}).get("logging", {})
        if logging.get("driver") != "local" or logging.get("options") != {"max-size": "20m", "max-file": "5"}:
            errors.append(f"ENG008: {name} requires bounded container stdout logging")
    return errors


def compose_errors(compose, isolated):
    errors = []
    services = compose.get("services", {})
    test_services = isolated.get("services", {})
    for name, service in [*services.items(), *test_services.items()]:
        errors.extend(security_errors(name, service))
    if not REQUIRED <= services.keys():
        errors.append("ENG007: Compose is missing a required service")
    for name in REQUIRED & services.keys():
        errors.extend(service_errors(name, services[name]))
    errors.extend(isolation_errors(services, test_services))
    return errors
