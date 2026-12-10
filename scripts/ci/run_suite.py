"""Execute a registered engineering suite, never arbitrary command text."""
import os
import subprocess
import sys

from scripts.ci.suite_registry import ROOT, load

SPECIAL = ("configuration", "logging", "database", "api", "lifecycle", "checkers",
           "dependency-audit", "architecture", "architecture-checkers", "database-real", "container")


def run(name):
    _, entries = load(ROOT)
    selected = SPECIAL
    if name:
        if name not in SPECIAL:
            raise ValueError("Unknown engineering suite: " + name)
        selected = (name,)
    environment = dict(os.environ)
    environment["SCAN_IMAGES"] = "1"
    for suite in selected:
        if not name and suite == "database-real":
            # The complete container suite runs the same real database checks.
            continue
        print("[engineering] " + suite, flush=True)
        subprocess.run(entries[suite]["command"], cwd=ROOT, env=environment, check=True)


def main():
    try:
        run(os.environ.get("ENGINEERING_SUITE", ""))
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        print("Engineering suite failed: " + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
