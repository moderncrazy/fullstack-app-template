#!/bin/sh
set -eu
generated=$(mktemp)
trap 'rm -f "$generated"' EXIT
frontend/node_modules/.bin/openapi-typescript docs/design/api/openapi.yaml -o "$generated"
if ! diff -u frontend/src/shared/api/generated.ts "$generated"; then
    echo 'API019: generated API types differ from OpenAPI' >&2
    exit 1
fi

backend/.venv/bin/python -m scripts.api.frontend_errors --check
