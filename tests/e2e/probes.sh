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
