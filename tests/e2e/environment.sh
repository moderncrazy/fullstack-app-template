# Shared isolated Compose lifecycle; source from repository-root test entrypoints.
export FRONTEND_PORT=0 BACKEND_PORT=0 POSTGRES_PORT=0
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
project=fullstack-verify-$$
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
    if ! compose down -v; then
        if [ "$result" -eq 0 ]; then result=1; fi
    fi
    exit "$result"
}
trap cleanup EXIT
run_database_checks() {
    export DB_VERIFY_PORT="$(compose port db 5432)" DB_VERIFY_PROJECT="$project"
    backend/.venv/bin/python -m scripts.database.verification
    backend/.venv/bin/python -m unittest discover -s tests/database -v
    backend/.venv/bin/python -m pytest -c backend/pyproject.toml backend/tests -m real_resources -q
}
