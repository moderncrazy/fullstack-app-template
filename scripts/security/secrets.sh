#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
if [ "${1:-}" = staged ]; then
    exec gitleaks git --staged --redact=100 --no-banner .
fi
base=${SECURITY_BASE:-}
if [ -z "$base" ]; then
    base=$(git rev-parse --verify HEAD^ 2>/dev/null || true)
fi
case "$base" in
    ''|0000000000000000000000000000000000000000)
        # An initial branch has no previous commit; scan its reachable history.
        exec gitleaks git --redact=100 --no-banner .
        ;;
esac
git rev-parse --verify "$base^{commit}" >/dev/null
git merge-base --is-ancestor "$base" HEAD
exec gitleaks git --redact=100 --no-banner --log-opts="$base..HEAD" .
