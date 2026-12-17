"""Read-only test case navigation, impact and requirement coverage."""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.test_cases.catalog import coverage, module, natural, refs, rows, scope
from scripts.test_cases.delivery import historical, spec_seeds
from scripts.wiki.git_context import head_commit
from scripts.wiki.index import KnowledgeIndex


def positive(text):
    value = int(text)
    if value < 1:
        raise ValueError("expected a positive integer")
    return value


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("get", "references", "list", "search", "impact", "backlinks", "coverage", "stats", "next-id"):
        sub = commands.add_parser(name)
        sub.add_argument("--json", action="store_true")
        sub.add_argument("--module", required=name == "next-id")
        if name in ("get", "references", "search", "impact", "backlinks"):
            sub.add_argument("target")
        if name == "next-id":
            sub.add_argument("--count", type=positive, default=1)
        if name == "coverage":
            sub.add_argument("--uncovered", action="store_true")
        if name in ("list", "search", "stats", "coverage", "backlinks", "impact"):
            sub.add_argument("--feature")
            sub.add_argument("--flow")
            sub.add_argument("--spec", type=Path)
        if name in ("list", "search", "backlinks", "impact", "stats"):
            filters(sub)
    return parser.parse_args()


def filters(sub):
    for flag in ("ac", "kind", "priority"):
        sub.add_argument("--" + flag)
    sub.add_argument("--category", action="append", default=[])
    sub.add_argument("--full", action="store_true")
    sub.add_argument("--limit", type=positive, default=50)
    sub.add_argument("--offset", type=int, default=0)


def selection(index, args):
    selected = index.active_ids()
    if args.module:
        selected &= {d.identifier for d in index.select() if module(d.path) == args.module}
    if args.feature or args.flow:
        selected &= {args.feature, args.flow}
    if args.spec:
        if not args.spec.is_file():
            raise ValueError("missing spec")
        selected &= scope(index, spec_seeds(args.spec)).keys()
    return selected


def matches(case, args):
    for option, field in (("kind", "caseKind"), ("priority", "priority")):
        value = getattr(args, option)
        if value and case[field] != value:
            return False
    if args.ac and args.ac not in case["acceptanceCriteria"]:
        return False
    if not set(args.category).issubset(case["categories"]):
        return False
    if args.command == "search":
        return args.target.casefold() in json.dumps(case, ensure_ascii=False).casefold()
    return True


def impact_paths(index, target):
    name = target.partition("#")[0]
    paths = scope(index, {name})
    if name != target:
        paths.pop(name)
        paths[target] = [target]
    return paths


def in_scope(args, path, selected, links):
    if args.module and module(path) != args.module:
        return False
    if (args.spec or args.feature or args.flow) and not selected.intersection(links):
        return False
    if args.command == "backlinks" and args.target not in links:
        return False
    return True


def candidates(index, records, args):
    selected = selection(index, args)
    paths = {}
    if args.command == "impact":
        paths = impact_paths(index, args.target)
    for case, path, number in records:
        links = refs(case)
        if not in_scope(args, path, selected, links) or not matches(case, args):
            continue
        item = dict(case, path=path, line=number)
        if args.command == "impact":
            item["via"] = [paths[key] for key in sorted(links & paths.keys())]
            if not item["via"]:
                continue
        if not args.full:
            for field in ("preconditions", "variables", "steps"):
                item.pop(field, None)
        yield item


def next_ids(root, records, args):
    code = args.module.upper().replace("_", "-")
    if not re.fullmatch("[A-Z][A-Z0-9]*(-[A-Z0-9]+)*", code):
        raise ValueError("invalid module code")
    prefix = "TC-" + code
    used = historical(root, head_commit(root))
    used.update(case["id"] for case, _, _ in records)
    highest = max((num for key, num in map(natural, used) if key == prefix), default=0)
    return [f"{prefix}-{highest+i:03}" for i in range(1, args.count + 1)]


def stats(items):
    summary = {"total": len(items), "categories": Counter(), "module": Counter()}
    for field in ("caseKind", "priority"):
        summary[field] = Counter(item[field] for item in items)
    for item in items:
        summary["categories"].update(item["categories"])
        summary["module"][module(item["path"])] += 1
    return summary


def lookup(records, args):
    for case, path, line in records:
        if case["id"] == args.target:
            if args.command == "get":
                return case
            return dict(path=path, line=line, references=sorted(refs(case)))
    raise ValueError("unknown case " + args.target)


def query(index, records, args):
    if args.command == "next-id":
        return next_ids(index.root, records, args)
    if args.command in ("get", "references"):
        return lookup(records, args)
    if args.command == "coverage":
        report = coverage(index, (row[0] for row in records), selection(index, args))
        if args.uncovered:
            return {key: value["missing"] for key, value in report.items()}
        return report
    items = list(candidates(index, records, args))
    if args.command == "stats":
        return stats(items)
    start = max(0, args.offset)
    return dict(total=len(items), items=items[start:start + args.limit])


def row_key(row):
    return natural(row[0]["id"])


def main():
    args = arguments()
    issues = []
    records = list(rows(ROOT, issues))
    if issues:
        raise ValueError(issues[0])
    result = query(KnowledgeIndex.load(ROOT), sorted(records, key=row_key), args)
    indent = 2
    if args.json:
        indent = None
    print(json.dumps(result, ensure_ascii=False, indent=indent))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError) as exc:
        sys.exit(str(exc))
