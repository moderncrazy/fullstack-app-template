"""Read-only Wiki CLI. Run using backend/.venv/bin/python."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.wiki.index import KnowledgeIndex
from scripts.wiki.impact import relationships, direct, traverse
from scripts.wiki.identifiers import history_ids, next_identifier
from scripts.wiki.git_context import head_commit, ensure_history
from scripts.wiki.test_references import acceptance_backlinks


def parser():
    root = argparse.ArgumentParser(description=__doc__)
    root.add_argument("--root", type=Path, default=ROOT)
    sub = root.add_subparsers(dest="command", required=True)
    for name in ("list", "get", "search", "references", "backlinks", "impact", "next-id"):
        command = sub.add_parser(name)
        command.add_argument("--json", action="store_true")
        command.add_argument("--status", choices=("active", "draft", "deprecated", "all"), default="active")
        if name in {"get", "references", "backlinks", "impact"}:
            command.add_argument("identifier")
        if name == "search":
            command.add_argument("keyword")
        if name in {"list", "search", "next-id"}:
            command.add_argument("--module")
            command.add_argument("--type", choices=("module", "feature", "flow", "rule", "decision"),
                                 required=name == "next-id")
    return root


def describe(document, full=False):
    result = {"path": document.path, "metadata": document.metadata}
    if full:
        result["content"] = document.content
    return result


def select_documents(index, args):
    documents = index.select(args.module, args.type, args.status)
    if args.command == "search":
        keyword = args.keyword.casefold()
        documents = (document for document in documents if keyword in document.content.casefold())
    return [describe(document) for document in documents]


def target_document(index, args):
    document = index.by_id.get(args.identifier)
    if not document or (args.status != "all" and document.status != args.status):
        raise ValueError("knowledge not found in requested status: " + args.identifier)
    return document


def query(index, args):
    if args.command in {"list", "search"}:
        return select_documents(index, args)
    if args.command == "next-id":
        root = index.root
        ensure_history(root)
        historical = history_ids(root, head_commit(root))
        return {"id": next_identifier(index, args.type, args.module, historical)}
    if args.command == "backlinks" and "#" in args.identifier:
        return acceptance_backlinks(index, args.identifier, args.status)
    document = target_document(index, args)
    if args.command == "get":
        return describe(document, full=True)
    edges = relationships(index)
    if args.status != "all":
        selected = {item.identifier for item in index.select(status=args.status)}
        inactive = set(index.by_id) - selected
        edges = [edge for edge in edges if edge.source not in inactive and edge.target not in inactive]
    if args.command == "references":
        return direct(edges, args.identifier)
    if args.command == "backlinks":
        return direct(edges, args.identifier, reverse=True)
    return {"source": args.identifier, "impacts": traverse(edges, args.identifier)}


def output(result, json_format):
    if json_format:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    if isinstance(result, dict) and "content" in result:
        print(result["path"])
        print(result["content"])
    elif isinstance(result, list):
        for item in result:
            print(json.dumps(item, ensure_ascii=False))
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))


def main():
    args = parser().parse_args()
    index = KnowledgeIndex.load(args.root)
    if index.issues:
        for issue in index.issues:
            print(f"{issue.path}:{issue.line}: {issue.rule}: {issue.message}", file=sys.stderr)
        return 1
    try:
        output(query(index, args), args.json)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
