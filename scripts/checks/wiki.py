"""Validate the confirmed Wiki foundation; no business content is mutated."""
import argparse
import sys
from pathlib import Path

from scripts.wiki.model import Problem, index_ids, load_pages
from scripts.wiki.markdown import acceptance_ids, explicit_ids, label_ids, links, target_path
from scripts.checks.wiki_structure import inspect_structure

ROOT = Path(__file__).resolve().parents[2]


def link_errors(page, pages, root):
    for _, label, target in links(page.body):
        path = target_path(page, target, root)
        identifiers = label_ids(label)
        if path is None:
            if identifiers:
                yield Problem(page.path, "WIKI008", "knowledge ID must link to a relative Wiki page")
            continue
        if path.suffix != ".md" and not identifiers:
            continue
        referenced = pages.get(path)
        if referenced is None:
            yield Problem(page.path, "WIKI008", "unknown Wiki link target " + target)
            continue
        if referenced.id and identifiers != {referenced.id}:
            yield Problem(page.path, "WIKI008", "link ID must match target " + referenced.id)
        if not referenced.id and identifiers:
            yield Problem(page.path, "WIKI008", "knowledge ID points to a root entry")


def reference_errors(page, ids):
    for identifier, ac in explicit_ids(page.body):
        target = ids.get(identifier)
        if target is None:
            yield Problem(page.path, "WIKI008", "unknown knowledge ID " + identifier)
            continue
        if ac and ac not in acceptance_ids(target):
            yield Problem(page.path, "WIKI009", "unknown acceptance reference " + identifier + "#" + ac)


def inspect_wiki(root):
    pages, problems = load_pages(root)
    ids, duplicates = index_ids(pages)
    problems.extend(duplicates)
    problems.extend(inspect_structure(pages, root))
    for page in pages.values():
        problems.extend(link_errors(page, pages, root))
        problems.extend(reference_errors(page, ids))
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    root = args.root / "docs/requirements"
    errors = inspect_wiki(root)
    for problem in errors:
        print(problem, file=sys.stderr)
    if errors:
        return 1
    print("Wiki foundation checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
