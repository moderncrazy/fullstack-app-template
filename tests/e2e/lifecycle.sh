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
wait_for "$backend/ready"
wait_for "$FRONTEND_ORIGIN/api/status"
echo 'Verified application restart after SIGTERM'
