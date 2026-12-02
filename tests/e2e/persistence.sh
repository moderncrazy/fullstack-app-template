# Real bind-mount, port ownership and recreation checks in the isolated project.
for service in db backend frontend; do
    case "$service" in
        db) source=$VERIFY_PGDATA; target=/var/lib/postgresql/data ;;
        backend) source=$VERIFY_BACKEND_LOGS; target=/app/logs ;;
        frontend) source=$VERIFY_FRONTEND_LOGS; target=/app/logs ;;
    esac
    container=$(compose ps -q "$service")
    test -n "$container"
    "$engine" inspect "$container" | python3 -c '
import json,sys
from pathlib import Path
container=json.load(sys.stdin)[0]
project,source,target=sys.argv[1:]
assert container["Config"]["Labels"]["com.docker.compose.project"]==project
mounts=[m for m in container["Mounts"] if m["Destination"]==target]
assert len(mounts)==1 and mounts[0]["Type"]=="bind" and mounts[0]["RW"],mounts
assert Path(mounts[0]["Source"]).resolve()==Path(source).resolve(),mounts
assert container["HostConfig"]["RestartPolicy"]["Name"] in ("no","")
' "$project" "$source" "$target"
done

# Use a real, isolated schema row. Stop and remove the database container,
# then recreate both apps while the database is absent.
row=$(compose exec -T db psql -X -qAt -v ON_ERROR_STOP=1 -U template -d template -c 'INSERT INTO service_metadata DEFAULT VALUES RETURNING id')
test -n "$row"
backend_log=$(compose exec -T backend tail -n 1 /app/logs/app.log)
frontend_log=$(compose exec -T frontend tail -n 1 /app/logs/app.log)
test -n "$backend_log"
test -n "$frontend_log"
compose stop db
compose rm -f db
compose up --no-build --no-deps --force-recreate -d backend frontend
backend="http://$(compose port backend 8100)"
export FRONTEND_ORIGIN="http://$(compose port frontend 3100)"
wait_for "$backend/health"
wait_for "$FRONTEND_ORIGIN/health"
test "$(curl -sS --max-time 5 -o /dev/null -w '%{http_code}' "$backend/ready")" = 503
test "$(curl -sS --max-time 5 -o /dev/null -w '%{http_code}' "$FRONTEND_ORIGIN/ready")" = 503
compose up --no-build -d db
wait_for "$backend/ready"
wait_for "$FRONTEND_ORIGIN/ready"
test "$(compose exec -T db psql -X -qAt -v ON_ERROR_STOP=1 -U template -d template -c "SELECT id FROM service_metadata WHERE id = $row")" = "$row"
compose exec -T backend grep -Fxq "$backend_log" /app/logs/app.log
compose exec -T frontend grep -Fxq "$frontend_log" /app/logs/app.log
for service in db backend frontend; do
    for attempt in $(seq 1 25); do
        container=$(compose ps -q "$service")
        health=$("$engine" inspect --format '{{.State.Health.Status}}' "$container")
        if [ "$health" = healthy ]; then break; fi
        sleep 1
    done
    test "$health" = healthy
done
echo 'Verified isolated bind mounts, database and log persistence after recreation, startup without PostgreSQL, recovery and container health checks'
