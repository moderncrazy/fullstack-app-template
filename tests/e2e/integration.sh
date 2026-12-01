#!/bin/sh
set -eu
. tests/e2e/environment.sh
compose up -d db
for attempt in $(seq 1 35); do
    if compose exec -T db pg_isready -h 127.0.0.1 -U template -d template >/dev/null 2>&1; then
        break
    fi
    sleep 1
done
compose exec -T db pg_isready -h 127.0.0.1 -U template -d template
run_database_checks
