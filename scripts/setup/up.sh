#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
. scripts/setup/runtime-directories.sh
COMPOSE=${COMPOSE:-docker compose}
engine=${COMPOSE%% *}
compose() { $COMPOSE "$@"; }
project=$(compose config --format json | python3 -c 'import json,sys; print(json.load(sys.stdin)["name"])')
test -n "$project"
# Never silently abandon a previous Named Volume for a new empty cluster.
create_runtime_dirs ./pgdata ./backend/logs ./frontend/logs
if "$engine" volume inspect "${project}_pgdata" >/dev/null 2>&1; then
    # PostgreSQL may own the directory with mode 0700; inspect read-only
    # with the container's administrative identity instead of the host user.
    if ! "$engine" run --rm --user 0 --entrypoint sh -v "$PWD/pgdata:/data:ro" docker.io/library/postgres:17-alpine -ec 'test -f /data/PG_VERSION'; then
        echo 'Existing PostgreSQL volume detected. Follow docs/deployment/README.md before switching to bind storage.' >&2
        exit 1
    fi
fi
compose build backend frontend
prepare_log_permissions
compose up --no-build -d
