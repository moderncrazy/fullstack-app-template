"""Current task references, excluding unchanged historical specifications."""
import re
from pathlib import Path

from .documents import ID, Issue, LINK, markdown_lines, local_target
from .structure import acceptance_ids

AC_REFERENCE = re.compile(ID.pattern + r"#(AC-\d+)")


def task_paths(root):
    return sorted((root / "development/tasks").glob("*/spec.md"))


def spec_issues(index, paths):
    for path in paths:
        absolute = index.root / path
        if not absolute.is_file():
            continue
        for number, line in markdown_lines(absolute.read_text(encoding="utf-8")):
            yield from line_issues(index, path, number, line)


def line_issues(index, path, number, line):
    for match in ID.finditer(line):
        name = match.group()
        document = index.by_id.get(name)
        if document is None or document.status != "active":
            yield Issue("WIKI016", path, number, "unknown or inactive knowledge " + name)
            continue
        suffix = line[match.end():]
        ac = re.match(r"#(AC-\d+)", suffix)
        if ac and ac.group(1) not in acceptance_ids(document):
            yield Issue("WIKI016", path, number, "unknown AC " + name + "#" + ac.group(1))
    for label, target in LINK.findall(line):
        names = ID.findall(label)
        resolved, _ = local_target(index.root, path, target)
        document = index.by_path.get(resolved)
        if not names and (document is None or not document.identifier):
            continue
        if document is None or names != [document.identifier]:
            yield Issue("WIKI016", path, number, "knowledge link does not match ID")
