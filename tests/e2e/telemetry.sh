# Source from verify.sh with its isolated Compose project and wait_for helper.
# A telemetry outage must not alter application readiness or the actual proxy response.
compose stop alloy
wait_for "$backend/ready"
wait_for "$FRONTEND_ORIGIN/api/status"
# Verify startup, not only requests from already-running applications.
compose up --no-build --no-deps --force-recreate -d backend frontend
backend="http://$(compose port backend 8100)"
export FRONTEND_ORIGIN="http://$(compose port frontend 3100)"
wait_for "$backend/ready"
wait_for "$FRONTEND_ORIGIN/api/status"
echo 'Verified application startup while collector is unavailable'
compose start alloy
wait_for "$backend/ready"
wait_for "$FRONTEND_ORIGIN/api/status"
echo 'Verified application responses during collector outage and recovery'

# Send real requests with known trace IDs so the receiver can verify emitted spans.
# Use the existing status/probe routes until the dedicated probe filtering task;
# that task must retain equivalent non-probe trace evidence.
verify_private_trace() {
    service=$1
    endpoint=$2
    trace_id=$(python3 -c 'import uuid; print(uuid.uuid4().hex)')
    parent_id=$(python3 -c 'import uuid; print(uuid.uuid4().hex[:16])')
    curl -fsS --max-time 5 -H "traceparent: 00-$trace_id-$parent_id-01" "$endpoint?token=trace-private-fixture-value" >/dev/null
    python3 - "$TRACE_EVIDENCE_ORIGIN/traces/$trace_id" "$service" <<'PY'
import json
import sys
import time
from urllib.request import urlopen

url, service = sys.argv[1:]
deadline = time.monotonic() + 25
while time.monotonic() < deadline:
    with urlopen(url, timeout=3) as response:
        spans = json.load(response)
    if any(span["service"] == service for span in spans):
        assert not any(span["sensitive_marker_present"] for span in spans), (
            "Sensitive query value present in exported trace for " + service
        )
        print("Verified exported trace excludes synthetic sensitive value for " + service)
        break
    time.sleep(1)
else:
    raise AssertionError("No exported trace received for " + service)
PY
}
verify_private_trace frontend-server "$FRONTEND_ORIGIN/api/status"
verify_private_trace backend "$backend/api/v1/system/status"
