"""Read case definitions without running actions or resolving variables."""
import json
import re
from collections import defaultdict, deque
from pathlib import Path

from scripts.wiki.documents import SLUG, Issue
from scripts.wiki.references import wiki_relationships
from scripts.wiki.structure import acceptance_ids

LIB = "docs/testing"
SAMPLES = "docs/templates/test-cases"
PATH = re.compile(rf"{LIB}/(?:modules/{SLUG}/(?:features|flows)|flows)/{SLUG}\.jsonl")
FIELDS = ("features", "flows", "acceptanceCriteria")


def natural(identifier):
    prefix, _, number = identifier.rpartition("-")
    return prefix, int(number)


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key " + key)
        result[key] = value
    return result


def invalid_constant(value):
    raise ValueError("invalid JSON constant " + value)


def decode(line):
    case = json.loads(line, object_pairs_hook=unique, parse_constant=invalid_constant)
    if not isinstance(case, dict):
        raise ValueError("expected one JSON object")
    return case


def read_rows(stream, name, issues):
    for number, line in enumerate(stream, 1):
        try:
            yield decode(line), name, number
        except ValueError as exc:
            issues.append(Issue("CASE002", name, number, str(exc)))


def lines(path, name, issues):
    try:
        with path.open(encoding="utf-8") as stream:
            yield from read_rows(stream, name, issues)
    except UnicodeError:
        issues.append(Issue("CASE002", name, 1, "expected UTF-8"))
    if not path.stat().st_size:
        issues.append(Issue("CASE002", name, 1, "empty file"))


def rows(root, issues):
    for path in sorted((root / LIB).rglob("*")):
        if not path.is_file():
            continue
        name = path.relative_to(root).as_posix()
        if not PATH.fullmatch(name) or path.is_symlink():
            issues.append(Issue("CASE001", name, 1, "invalid case path"))
            continue
        yield from lines(path, name, issues)


def owner_path(path):
    return path.replace(LIB, "docs/requirements", 1).removesuffix(".jsonl") + ".md"


def refs(case):
    return set().union(*(case.get(field, []) for field in FIELDS))


def module(path):
    parts = Path(path).parts
    if parts[2] == "modules":
        return parts[3]
    return "global"


def scope(index, seeds):
    """Follow incoming business references only. Index links do not propagate."""
    edges, _ = wiki_relationships(index)
    incoming = defaultdict(list)
    active = index.active_ids()
    for edge in edges:
        if edge.kind != "index_entry" and edge.source in active:
            incoming[edge.target].append(edge.source)
    paths = {name: [name] for name in sorted(seeds)}
    queue = deque(paths)
    while queue:
        target = queue.popleft()
        for source in incoming[target]:
            if source not in paths:
                paths[source] = paths[target] + [source]
                queue.append(source)
    return paths


def coverage(index, cases, selected):
    covered = set()
    for case in cases:
        covered.update(refs(case))
    targets = {"feature": set(), "flow": set(), "ac": set()}
    for doc in index.select():
        kind = doc.metadata.get("type")
        if doc.identifier not in selected or kind not in ("feature", "flow"):
            continue
        targets[kind].add(doc.identifier)
        for ac in acceptance_ids(doc):
            targets["ac"].add(doc.identifier + "#" + ac)
    result = {}
    for kind, ids in targets.items():
        count = len(ids & covered)
        percent = None
        if ids:
            percent = round(100 * count / len(ids), 2)
        result[kind] = dict(total=len(ids), covered=count, percent=percent, missing=sorted(ids - covered))
    return result
