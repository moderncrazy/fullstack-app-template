"""Fail closed unless every required full-verification job succeeded."""
import json
import os
import sys

REQUIRED = frozenset({"quality", "application", "security", "integration"})


def gate_errors(results):
    if not isinstance(results, dict):
        return ["Required CI results must be a mapping"]
    errors = []
    if set(results) != REQUIRED:
        errors.append("Required CI job set differs from the full verification plan")
    for name in sorted(REQUIRED):
        result = results.get(name)
        if not isinstance(result, dict) or result.get("result") != "success":
            errors.append(f"Required job did not succeed: {name}")
    return errors


def main():
    try:
        results = json.loads(os.environ["NEEDS_JSON"])
        errors = gate_errors(results)
    except (KeyError, ValueError):
        errors = ["Missing or invalid required CI job results"]
    for error in errors:
        print(error, file=sys.stderr)
    if not errors:
        print("Every required full-verification job succeeded")
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
