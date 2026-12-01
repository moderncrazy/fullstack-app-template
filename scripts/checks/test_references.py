"""Run test AC checks without executing application tests or other Wiki gates."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.wiki.index import KnowledgeIndex
from scripts.wiki.test_references import reference_issues


def main():
    issues = list(reference_issues(KnowledgeIndex.load(ROOT)))
    for issue in issues:
        print(f"{issue.path}:{issue.line}: {issue.rule}: {issue.message}", file=sys.stderr)
    return int(bool(issues))


if __name__ == "__main__":
    sys.exit(main())
