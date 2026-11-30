"""Read-only Wiki lookup. Search returns metadata, get returns one page."""
import argparse
import json
import sys
from pathlib import Path

from scripts.wiki.impact import analyze
from scripts.wiki.model import index_ids, load_pages, summary
from scripts.wiki.references import backlinks, references

ROOT = Path(__file__).resolve().parents[2]


def search(ids, query, status):
    query = query.casefold().strip()
    matches = []
    for page in ids.values():
        if status != "all" and page.status != status:
            continue
        if query in (page.id + " " + page.title + " " + page.body + " " + (page.module or "")).casefold():
            matches.append(summary(page))
    return matches


def query_page(args, pages, ids, root):
    page = ids.get(args.value)
    if page is None:
        raise ValueError("unknown knowledge ID: " + args.value)
    if args.command == "get":
        return {**summary(page), "body": page.body}
    if args.command == "impact":
        return analyze(page, pages, ids, root, args.status)
    if args.command == "references":
        return [summary(item) for item in references(page, pages, ids, root)]
    return [summary(item) for item in backlinks(page, pages, ids, root)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("get", "references", "backlinks"):
        commands.add_parser(name).add_argument("value")
    impact = commands.add_parser("impact")
    impact.add_argument("value")
    impact.add_argument("--status", choices=("active", "all"), default="active")
    find = commands.add_parser("search")
    find.add_argument("value")
    find.add_argument("--status", choices=("active", "draft", "deprecated", "all"), default="active")
    args = parser.parse_args()
    root = args.root / "docs/requirements"
    pages, problems = load_pages(root)
    ids, duplicates = index_ids(pages)
    if problems or duplicates:
        for problem in problems + duplicates:
            print(problem, file=sys.stderr)
        return 1
    try:
        if args.command == "search":
            result = search(ids, args.value, args.status)
        else:
            result = query_page(args, pages, ids, root)
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
