#!/bin/sh
set -eu
export FRONTEND_PORT=0 BACKEND_PORT=0 POSTGRES_PORT=0
export BACKEND_ENV_FILE=./backend/.env.example FRONTEND_ENV_FILE=./frontend/.env.example
export FRONTEND_INTERNAL_PORT=3100 BACKEND_INTERNAL_PORT=8100
export POSTGRES_USER=template POSTGRES_PASSWORD=template POSTGRES_DB=template
export DATABASE_URL=postgresql://template:template@db:5432/template
export BACKEND_URL=http://backend:8100 FARO_COLLECTOR_URL=http://alloy:12347/collect
export OTEL_EXPORTER_OTLP_TRACES_ENDPOINT=http://alloy:4318/v1/traces
export TELEMETRY_ENABLED=true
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
    compose down -v || true
    exit "$result"
}
trap cleanup EXIT
ALLOY_CONFIG=./docs/deployment/alloy.alloy compose run --rm --no-deps alloy     validate --stability.level=experimental /etc/alloy/config.alloy
export ALLOY_CONFIG=./tests/e2e/alloy.alloy
compose up --build -d
backend="http://$(compose port backend 8100)"
export FRONTEND_ORIGIN="http://$(compose port frontend 3100)"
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
# Runtime allowlist: browser receives no internal addresses or logging/database configuration.
curl -fsS "$FRONTEND_ORIGIN/api/telemetry" | python3 -c 'import json,sys; value=json.load(sys.stdin); assert set(value)=={"http_timeout_ms","telemetry_enabled","browser"}; assert "backend" not in json.dumps(value["browser"]); assert "collector_url" not in json.dumps(value)'
compose exec -T frontend sh -c 'test -d /app/.output/public && ! grep -R -F "http://backend:8100" /app/.output/public'
test "$(compose exec -T backend id -u)" -ne 0
test "$(compose exec -T frontend id -u)" -ne 0
test "$(compose exec -T db psql -U template -d template -Atc     "select count(*) from information_schema.columns where table_name = 'service_metadata'")" = 2
export DB_VERIFY_PORT="$(compose port db 5432)" DB_VERIFY_PROJECT="$project"
backend/.venv/bin/python -m scripts.database.verification
backend/.venv/bin/python -m unittest discover -s tests/database -v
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
curl -fsS --max-time 5 "$FRONTEND_ORIGIN/?token=example-secret" >/dev/null
if compose exec -T frontend cat /app/logs/app.log | grep -q example-secret; then
    echo 'Sensitive query value present in frontend logs' >&2
    exit 1
fi
for service in backend frontend; do
    logged=$(compose exec -T "$service" tail -n 1 /app/logs/app.log)
    compose logs --no-log-prefix "$service" | grep -Fxq "$logged"
done

compose exec -T frontend node --input-type=module <<'JS'
import { utimesSync, writeFileSync } from 'node:fs'
const yesterday = new Date(Date.now() - 24 * 60 * 60 * 1000)
const eightDaysAgo = new Date(Date.now() - 8 * 24 * 60 * 60 * 1000)
utimesSync('logs/app.log', yesterday, yesterday)
writeFileSync('logs/app-expired.zip', '')
utimesSync('logs/app-expired.zip', eightDaysAgo, eightDaysAgo)
JS
curl -fsS --max-time 5 "$FRONTEND_ORIGIN/" >/dev/null
compose exec -T frontend node --input-type=module <<'JS'
import assert from 'node:assert/strict'
import { readdirSync, readFileSync, truncateSync } from 'node:fs'
import { unzipSync } from 'fflate'
const archives = readdirSync('logs').filter((name) => name.endsWith('.zip'))
assert.equal(archives.length, 1)
assert.notEqual(archives[0], 'app-expired.zip')
assert.ok(unzipSync(readFileSync(`logs/${archives[0]}`))['app.log'].byteLength > 0)
truncateSync('logs/app.log', 20_000_000)
JS
curl -fsS --max-time 5 "$FRONTEND_ORIGIN/" >/dev/null
compose exec -T frontend node --input-type=module <<'JS'
import assert from 'node:assert/strict'
import { readdirSync, readFileSync } from 'node:fs'
import { unzipSync } from 'fflate'
const archives = readdirSync('logs').filter((name) => name.endsWith('.zip'))
assert.equal(archives.length, 2)
assert.ok(archives.some((name) =>
  unzipSync(readFileSync(`logs/${name}`))['app.log'].byteLength === 20_000_000))
assert.equal(JSON.parse(readFileSync('logs/app.log', 'utf8')).status_code, 200)
JS
echo 'Verified images, database recovery, browser, trace, dual logging and log rotation'
