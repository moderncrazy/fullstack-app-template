#!/bin/sh
set -eu
generated=$(mktemp)
trap 'rm -f "$generated"' EXIT
frontend/node_modules/.bin/openapi-typescript docs/design/api/openapi.yaml -o "$generated"
diff -u frontend/src/shared/api/generated.ts "$generated"

backend/.venv/bin/python -m scripts.api.frontend_errors --check
