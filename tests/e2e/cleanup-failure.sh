#!/bin/sh
# Exercise the real failure trap on an isolated DB-only Compose project.
set -eu
output=$(mktemp)
trap 'rm -f "$output"' EXIT
status=0
sh -ec '
    . tests/e2e/environment.sh
    printf "cleanup-fixture-project=%s\n" "$project"
    printf "cleanup-fixture-directory=%s\n" "$resource_dir"
    compose up -d db
    test -n "$(compose ps -q db)"
    echo "cleanup-fixture-started"
    exit 23
' >"$output" 2>&1 || status=$?
if [ "$status" -ne 23 ] || ! grep -qx cleanup-fixture-started "$output"; then
    cat "$output" >&2
    exit 1
fi
project=$(sed -n 's/^cleanup-fixture-project=//p' "$output")
directory=$(sed -n 's/^cleanup-fixture-directory=//p' "$output")
case "$project" in fullstack-verify-*) ;; *) exit 1 ;; esac
test -n "$directory"
test ! -e "$directory"
engine=${COMPOSE:-docker compose}
engine=${engine%% *}
test -z "$("$engine" ps -aq --filter "label=com.docker.compose.project=$project")"
test -z "$("$engine" network ls -q --filter "label=com.docker.compose.project=$project")"
test -z "$("$engine" volume ls -q --filter "label=com.docker.compose.project=$project")"
echo 'Verified real failure preserves nonzero exit status and removes isolated project and directories'
