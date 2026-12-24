"""Read Compose v2 health without starting or modifying services."""
import json
import subprocess
import sys

SERVICES = ("db", "backend", "frontend")


def check(command):
    result = subprocess.run(
        [*command, "ps", "--all", "--format", "json", *SERVICES],
        check=True, capture_output=True, text=True,
    )
    raw = result.stdout.strip()
    if raw.startswith("["):
        rows = json.loads(raw)
    else:
        rows = [json.loads(line) for line in raw.splitlines() if line.strip()]
    for service in SERVICES:
        instances = [row for row in rows if row.get("Service") == service]
        if not instances or any(
            row.get("State") != "running" or row.get("Health") != "healthy"
            for row in instances
        ):
            raise SystemExit(f"{service} missing or unhealthy")


if __name__ == "__main__":
    try:
        check(sys.argv[1:])
    except (OSError, subprocess.CalledProcessError, json.JSONDecodeError) as exc:
        raise SystemExit(f"Compose health query failed: {exc}") from exc
