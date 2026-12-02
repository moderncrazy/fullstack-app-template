# Inspect the built runtime images directly, without Compose bind mounts or env files.
# Sourced after the existing isolated build, before application integration checks.
(
    set -eu
    engine=${COMPOSE:-docker compose}
    engine=${engine%% *}
    for service in backend frontend; do
        image=$(compose images -q "$service")
        test -n "$image"
        "$engine" run --rm --entrypoint sh "$image" -ec '
            test "$(id -u)" -ne 0
            test "$(pwd)" = /app
            test -d /app/logs
            test -w /app/logs
            test -z "$(ls -A /app/logs)"
            test -r /app/build-info.json
            test ! -w /app/build-info.json
            for path in .git .env .env.example pgdata tests docs development coverage test-results playwright-report .security-reports; do
                test ! -e "/app/$path"
            done
            case "$1" in
                backend)
                    test -x /app/.venv/bin/python
                    test -d /app/app
                    test -d /app/config
                    test ! -e /app/.venv/bin/pytest
                    test ! -e /app/uv.lock
                    ;;
                frontend)
                    test -f /app/.output/server/index.mjs
                    test -d /app/.output/public
                    test -d /app/config
                    test ! -e /app/node_modules/@playwright/test
                    test ! -e /app/node_modules/vitest
                    test ! -e /app/package-lock.json
                    test ! -e /usr/local/lib/node_modules/npm
                    test ! -e /usr/local/bin/npm
                    test ! -e /usr/local/bin/npx
                    ;;
                *) exit 1 ;;
            esac
        ' sh "$service"
        printf 'Verified clean non-root runtime image and production artifacts: %s\n' "$service"
    done
)
