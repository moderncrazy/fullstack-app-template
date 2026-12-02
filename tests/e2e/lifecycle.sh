# Source after the existing tests and before the image scan. Only isolated containers.
# Each service receives SIGTERM through Compose's normal stop operation.
for service in frontend backend; do
    started=$(date +%s)
    compose stop -t 40 "$service"
    elapsed=$(($(date +%s) - started))
    test "$elapsed" -le 35
    # A stopped container remains readable; verify application cleanup actually ran.
    compose logs --no-log-prefix "$service" | grep -q '"event":"shutdown_complete"'
    printf 'Verified SIGTERM cleanup for %s in %ss\n' "$service" "$elapsed"
done
compose start backend frontend
# Ephemeral host port mappings may change when a container is restarted.
# Resolve both endpoints again from this isolated Compose project.
backend_address=$(compose port backend 8100)
frontend_address=$(compose port frontend 3100)
test -n "$backend_address"
test -n "$frontend_address"
backend="http://$backend_address"
export FRONTEND_ORIGIN="http://$frontend_address"
printf 'Resolved restarted application endpoints: backend=%s frontend=%s\n' "$backend" "$FRONTEND_ORIGIN"
wait_for "$backend/ready"
wait_for "$FRONTEND_ORIGIN/api/status"
echo 'Verified application restart after SIGTERM'
