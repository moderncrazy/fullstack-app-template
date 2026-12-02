#!/bin/sh
set -eu
sh tests/e2e/cleanup-failure.sh
. tests/e2e/environment.sh
ALLOY_CONFIG=./docs/deployment/alloy.alloy compose run --rm --no-deps alloy     validate --stability.level=experimental /etc/alloy/config.alloy
export ALLOY_CONFIG=./tests/e2e/alloy.alloy
. tests/e2e/build.sh
build_runtime_images
prepare_log_permissions
compose up --no-build -d
. tests/e2e/images.sh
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
run_database_checks
. tests/e2e/probes.sh
. tests/e2e/version.sh
. tests/e2e/telemetry.sh
npm --prefix frontend run test:e2e
backend_transitions=$(probe_transition_count backend)
frontend_transitions=$(probe_transition_count frontend)
compose stop db
wait_for "$backend/health"
test "$(curl -sS -o /dev/null -w '%{http_code}' "$backend/ready")" = 503
probe_ok "$FRONTEND_ORIGIN/health" healthy
test "$(curl -sS -o /dev/null -w '%{http_code}' "$FRONTEND_ORIGIN/ready")" = 503
EXPECT_DB_READY=false npm --prefix frontend run test:e2e
compose start db
wait_for "$backend/ready"
wait_for "$FRONTEND_ORIGIN/ready"
probe_ok "$FRONTEND_ORIGIN/ready" ready
verify_probe_transitions backend "$backend_transitions"
verify_probe_transitions frontend "$frontend_transitions"
echo 'Verified readiness failure and recovery log transitions'
compose exec -T backend test -s /app/logs/app.log
compose exec -T frontend test -s /app/logs/app.log
curl -fsS --max-time 5 "$backend/api/v1/system/status?token=example-secret" >/dev/null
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
. tests/e2e/lifecycle.sh
. tests/e2e/persistence.sh
if [ "${SCAN_IMAGES:-0}" = 1 ]; then
    normalize_image_id() {
        digest=${1#sha256:}
        if ! printf '%s\n' "$digest" | grep -Eq '^[0-9a-f]{64}$'; then
            echo 'Invalid Compose image ID' >&2
            return 1
        fi
        printf 'sha256:%s\n' "$digest"
    }
    backend_image=$(normalize_image_id "$(compose images -q backend)")
    frontend_image=$(normalize_image_id "$(compose images -q frontend)")
    printf 'Scanning verified local images: backend=%s frontend=%s\n' "$backend_image" "$frontend_image"
    make image-scan IMAGES="$backend_image $frontend_image"
    if [ -n "${IMAGE_EVIDENCE_FILE:-}" ]; then
        python3 -m scripts.ci.image_evidence "$backend_image" "$frontend_image"
    fi
fi
echo 'Verified images, database recovery, browser, trace, dual logging and log rotation'
