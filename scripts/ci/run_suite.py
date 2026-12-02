"""Execute a registered engineering suite, never arbitrary command text."""
import os
import subprocess
import sys

from scripts.ci.suite_registry import ROOT, load

SPECIAL = ("configuration", "logging", "database", "api", "lifecycle", "checkers",
           "dependency-audit", "database-real", "container")


def run(name):
    _, entries = load(ROOT)
    selected = SPECIAL
    if name:
        if name not in SPECIAL:
            raise ValueError("Unknown engineering suite: " + name)
        selected = (name,)
    for suite in selected:
        print("[engineering] " + suite, flush=True)
        subprocess.run(entries[suite]["command"], cwd=ROOT, check=True)


def main():
    try:
        run(os.environ.get("ENGINEERING_SUITE", ""))
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        print("Engineering suite failed: " + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
