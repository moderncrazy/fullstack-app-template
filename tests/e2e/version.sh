# Verify actual container HTTP response against independent manifest and image label.
verify_version() {
    service=$1
    origin=$2
    expected_version=$3
    curl -fsS --max-time 5 "$origin/version" | python3 -c '
import json,sys
body=json.load(sys.stdin)
service,version,sha=sys.argv[1:]
assert body["code"]==0 and body["error"] is None
assert body["data"]=={"service":service,"version":version,"commit_sha":sha},body
' "$service" "$expected_version" "$SOURCE_COMMIT"
    image=$(compose images -q "$service")
    test -n "$image"
    engine=${COMPOSE:-docker compose}
    engine=${engine%% *}
    revision=$("$engine" image inspect --format '{{index .Config.Labels "org.opencontainers.image.revision"}}' "$image")
    test "$revision" = "$SOURCE_COMMIT"
    compose exec -T "$service" sh -c 'test -r /app/build-info.json && test ! -w /app/build-info.json'
    printf 'Verified %s version, source commit, immutable metadata and image revision\n' "$service"
}
backend_version=$(python3 -c 'import tomllib; print(tomllib.load(open("backend/pyproject.toml","rb"))["project"]["version"])')
frontend_version=$(node -p 'require("./frontend/package.json").version')
verify_version backend "$backend" "$backend_version"
verify_version frontend "$FRONTEND_ORIGIN" "$frontend_version"
