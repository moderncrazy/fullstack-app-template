# Source from verify.sh; only the current isolated Compose project.
probe_ok() {
    endpoint=$1
    expected=$2
    curl -fsS --max-time 5 "$endpoint" | python3 -c 'import json,sys; value=json.load(sys.stdin); assert value["code"]==0 and value["data"]["status"]==sys.argv[1] and value["error"] is None' "$expected"
}
for origin in "$backend" "$FRONTEND_ORIGIN"; do
    probe_ok "$origin/health" healthy
    probe_ok "$origin/ready" ready
done
echo 'Verified both health and readiness endpoints'

# Let existing batches drain before the isolated probe-only window.
# Both SDKs batch spans; the evidence endpoint counts all spans, including orphan SQL roots.
span_count() {
    curl -fsS --max-time 5 "$TRACE_EVIDENCE_ORIGIN/span-count" |
        python3 -c 'import json,sys; print(json.load(sys.stdin)["count"])'
}
probe_log_count() {
    compose logs --no-log-prefix "$1" | python3 -c '
import json,sys
count=0
for line in sys.stdin:
    try:
        entry=json.loads(line)
    except ValueError:
        continue
    if entry.get("event")=="http_request" and entry.get("url","").split("?",1)[0] in ("/health","/ready"):
        count+=1
print(count)'
}
sleep 8
before_spans=$(span_count)
test "$(probe_log_count backend)" = 0
test "$(probe_log_count frontend)" = 0
for origin in "$backend" "$FRONTEND_ORIGIN"; do
    probe_ok "$origin/health" healthy
    probe_ok "$origin/ready" ready
done
sleep 8
after_spans=$(span_count)
test "$before_spans" = "$after_spans" || {
    echo "Probe-only window produced exported spans: before=$before_spans after=$after_spans" >&2
    exit 1
}
test "$(probe_log_count backend)" = 0
test "$(probe_log_count frontend)" = 0
echo 'Verified successful machine probes emit neither request INFO logs nor exported spans'

probe_transition_count() {
    compose logs --no-log-prefix "$1" | python3 -c '
import json,sys
count=0
for line in sys.stdin:
    try:
        entry=json.loads(line)
    except ValueError:
        continue
    if entry.get("path")=="/ready" and entry.get("event") in ("probe_failed","probe_recovered"):
        count+=1
print(count)'
}

verify_probe_transitions() {
    compose logs --no-log-prefix "$1" | python3 -c '
import json,sys
events=[]
for line in sys.stdin:
    try:
        entry=json.loads(line)
    except ValueError:
        continue
    if entry.get("path")=="/ready" and entry.get("event") in ("probe_failed","probe_recovered"):
        events.append((entry["event"], entry["status_code"]))
assert events[int(sys.argv[1]):]==[("probe_failed",503),("probe_recovered",200)], events' "$2"
}
