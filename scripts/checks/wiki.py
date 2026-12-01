"""Wiki deterministic gate. Use locked backend Python for YAML and DDL parser."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.wiki.index import KnowledgeIndex
from scripts.wiki.structure import structure_issues
from scripts.wiki.references import wiki_relationships, index_issues


def inspect_wiki(root):
    index = KnowledgeIndex.load(root)
    yield from index.issues
    for document in index.documents:
        yield from structure_issues(document)
    references, issues = wiki_relationships(index)
    yield from issues
    yield from index_issues(index, references)


def main():
    issues = list(inspect_wiki(ROOT))
    for issue in issues:
        print(f"{issue.path}:{issue.line}: {issue.rule}: {issue.message}", file=sys.stderr)
    return int(bool(issues))


if __name__ == "__main__":
    sys.exit(main())
