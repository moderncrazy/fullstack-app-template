"""Wiki deterministic gate. Use locked backend Python for YAML and DDL parser."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.wiki.index import KnowledgeIndex
from scripts.wiki.structure import structure_issues
from scripts.wiki.references import wiki_relationships, index_issues
from scripts.wiki.module_map import module_issues
from scripts.wiki.contracts import contract_issues
from scripts.wiki.code_relations import records, requirement_issues
from scripts.wiki.identifiers import historical_issues
from scripts.wiki.git_context import repository, resolve_base, changed_specs
from scripts.wiki.specs import spec_issues
from scripts.wiki.test_references import reference_issues


def inspect_wiki(root):
    index = KnowledgeIndex.load(root)
    yield from index.issues
    for document in index.documents:
        yield from structure_issues(document)
    references, issues = wiki_relationships(index)
    yield from issues
    yield from index_issues(index, references)
    yield from module_issues(index)
    current_contracts = [ref for ref in references if index.by_path[ref.path].status != "deprecated"]
    yield from contract_issues(index.root, current_contracts)
    yield from requirement_issues(index, records(index.root))
    yield from reference_issues(index)


def main():
    try:
        index = KnowledgeIndex.load(ROOT)
        git_root = repository(ROOT)
        base = resolve_base(git_root)
        issues = list(inspect_wiki(ROOT))
        issues.extend(historical_issues(index, git_root, base))
        issues.extend(spec_issues(index, changed_specs(ROOT, git_root, base)))
    except (ValueError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    for issue in issues:
        print(f"{issue.path}:{issue.line}: {issue.rule}: {issue.message}", file=sys.stderr)
    return int(bool(issues))


if __name__ == "__main__":
    sys.exit(main())
