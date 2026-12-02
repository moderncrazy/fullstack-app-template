# Shared isolated Compose lifecycle; source from repository-root test entrypoints.
export FRONTEND_PORT=0 BACKEND_PORT=0 POSTGRES_PORT=0
export COMPOSE_PORT_PREFIX=127.0.0.1:
export BACKEND_ENV_FILE=./backend/.env.example FRONTEND_ENV_FILE=./frontend/.env.example
export FRONTEND_INTERNAL_PORT=3100 BACKEND_INTERNAL_PORT=8100
export POSTGRES_USER=template POSTGRES_PASSWORD=template POSTGRES_DB=template
export DATABASE_URL=postgresql://template:template@db:5432/template
export BACKEND_URL=http://backend:8100 FARO_COLLECTOR_URL=http://alloy:12347/collect
export OTEL_EXPORTER_OTLP_TRACES_ENDPOINT=http://alloy:4318/v1/traces
export TELEMETRY_ENABLED=true
# A dirty local tree cannot be represented faithfully by its HEAD SHA.
SOURCE_COMMIT=unknown
if [ -z "$(git status --porcelain)" ]; then
    SOURCE_COMMIT=$(git rev-parse HEAD)
fi
if [ "${CI:-false}" = true ] && [ "$SOURCE_COMMIT" = unknown ]; then
    echo 'CI build requires a clean checked-out source commit' >&2
    exit 1
fi
export SOURCE_COMMIT
project=fullstack-verify-$(python3 -c 'import uuid; print(uuid.uuid4().hex[:12])')
resource_dir=$(mktemp -d "${TMPDIR:-/tmp}/fullstack-verify-XXXXXXXX")
resource_dir=$(cd "$resource_dir" && pwd -P)
export VERIFY_PGDATA="$resource_dir/pgdata"
export VERIFY_BACKEND_LOGS="$resource_dir/backend/logs"
export VERIFY_FRONTEND_LOGS="$resource_dir/frontend/logs"
export COMPOSE="${COMPOSE:-docker compose}"
engine=${COMPOSE%% *}

compose() {
    # COMPOSE can select "docker compose" or "podman compose".
    ${COMPOSE:-docker compose} --env-file .env.example -p "$project" -f compose.yaml -f tests/e2e/compose.yaml "$@"
}
cleanup() {
    result=$?
    if [ "$result" -ne 0 ]; then
        compose ps || true
        compose logs --tail 30 || true
    fi
    if compose down -v; then
        # The official PG image may own files as its container UID. Only the
        # mktemp-created directory is exposed to the cleanup helper.
        rmdir "$VERIFY_PGDATA" "$VERIFY_BACKEND_LOGS" "$VERIFY_FRONTEND_LOGS" 2>/dev/null || true
        rmdir "$resource_dir/backend" "$resource_dir/frontend" 2>/dev/null || true
        if ! rmdir "$resource_dir" 2>/dev/null; then
            if "$engine" run --rm --user 0 --entrypoint sh -v "$resource_dir:/cleanup" docker.io/library/postgres:17-alpine -ec 'rm -rf /cleanup/pgdata /cleanup/backend /cleanup/frontend' && rmdir "$resource_dir"; then
                echo "Removed isolated runtime directories: $project"
            else
                echo "Unable to remove isolated directory: $resource_dir" >&2
                result=1
            fi
        fi
    else
        echo "Compose cleanup failed; preserving isolated directory: $resource_dir" >&2
        result=1
    fi
    exit "$result"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
. scripts/setup/runtime-directories.sh
create_runtime_dirs "$VERIFY_PGDATA" "$VERIFY_BACKEND_LOGS" "$VERIFY_FRONTEND_LOGS"
# Verify effective Compose merge before creating any container.
compose config --format json | python3 -c '
import json, os, sys
from pathlib import Path
config=json.load(sys.stdin)
assert config["name"]==sys.argv[1]
for name, env, target in (
    ("db","VERIFY_PGDATA","/var/lib/postgresql/data"),
    ("backend","VERIFY_BACKEND_LOGS","/app/logs"),
    ("frontend","VERIFY_FRONTEND_LOGS","/app/logs"),
):
    service=config["services"][name]
    mounts=[m for m in service["volumes"] if m["target"]==target]
    assert len(mounts)==1 and mounts[0]["type"]=="bind"
    assert Path(mounts[0]["source"]).resolve()==Path(os.environ[env]).resolve()
    assert service.get("restart")=="no"
    assert all(p.get("host_ip")=="127.0.0.1" for p in service["ports"])
' "$project"

run_database_checks() {
    db_container=$(compose ps -q db)
    test -n "$db_container"
    test "$("$engine" inspect --format '{{index .Config.Labels "com.docker.compose.project"}}' "$db_container")" = "$project"
    export DB_VERIFY_PORT="$(compose port db 5432)" DB_VERIFY_PROJECT="$project"
    test "$("$engine" port "$db_container" 5432/tcp)" = "$DB_VERIFY_PORT"
    backend/.venv/bin/python -m scripts.database.verification
    backend/.venv/bin/python -m unittest discover -s tests/database -v
    backend/.venv/bin/python -m pytest -c backend/pyproject.toml backend/tests -m real_resources -q
}
