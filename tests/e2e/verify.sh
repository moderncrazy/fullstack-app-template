#!/bin/sh
set -eu
export ALLOY_CONFIG=./tests/e2e/alloy.alloy
export FRONTEND_PORT=0 BACKEND_PORT=0
export TELEMETRY_ENABLED=true
project=fullstack-verify-$$
compose() {
    # COMPOSE can select "docker compose" or "podman compose".
    ${COMPOSE:-docker compose} -p "$project" -f compose.yaml -f tests/e2e/compose.yaml "$@"
}
cleanup() {
    result=$?
    if [ "$result" -ne 0 ]; then
        compose ps || true
        compose logs --tail 30 || true
    fi
    compose down -v || true
    exit "$result"
}
trap cleanup EXIT
compose up --build -d
backend="http://$(compose port backend 8000)"
export FRONTEND_ORIGIN="http://$(compose port frontend 3000)"
export TRACE_EVIDENCE_ORIGIN="http://$(compose port trace-evidence 4319)"
wait_for() {
    url=$1
    for attempt in $(seq 1 35); do
        if curl -fsS --max-time 5 "$url" >/dev/null 2>&1; then return 0; fi
        sleep 1
    done
    curl -fsS --max-time 5 "$url"
}
wait_for "$backend/ready"
wait_for "$FRONTEND_ORIGIN/"
test "$(compose exec -T backend id -u)" -ne 0
test "$(compose exec -T frontend id -u)" -ne 0
test "$(compose exec -T db psql -U template -d template -Atc     "select count(*) from information_schema.columns where table_name = 'service_metadata'")" = 2
npm --prefix frontend run test:e2e
compose stop db
wait_for "$backend/health"
test "$(curl -sS -o /dev/null -w '%{http_code}' "$backend/ready")" = 503
EXPECT_DB_READY=false npm --prefix frontend run test:e2e
compose start db
wait_for "$backend/ready"
compose exec -T backend test -s /app/logs/app.log
compose exec -T frontend test -s /app/logs/app.log
curl -fsS --max-time 5 "$backend/health?token=example-secret" >/dev/null
if compose exec -T backend cat /app/logs/app.log | grep -q example-secret; then
    echo 'Sensitive query value present in backend logs' >&2
    exit 1
fi
