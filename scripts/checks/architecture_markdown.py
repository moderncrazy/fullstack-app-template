"""Small deterministic parser for the architecture document conventions."""
import re
from pathlib import Path
from urllib.parse import unquote

ENTRY = Path("docs/design/architecture/architecture.md")
LINK = re.compile(r"!?\[[^\]]+\]\(([^)\s]+)\)")
FENCE = re.compile(r"^ {0,3}(\x60{3,}|~{3,})\s*(.*?)\s*$")
HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.+?)\s*#*\s*$")


def read_lines(path):
    lines = []
    fence = ""
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        match = FENCE.match(line)
        if fence:
            if match and match[1][0] == fence[0] and len(match[1]) >= len(fence) and not match[2]:
                fence = ""
                lines.append((path, number, line, "close"))
            else:
                lines.append((path, number, line, "code"))
        elif match:
            fence = match[1]
            lines.append((path, number, line, "open"))
        else:
            lines.append((path, number, line, "text"))
    return lines


def sections(lines, level):
    groups = []
    current = None
    for item in lines:
        match = HEADING.match(item[2])
        if item[3] == "text" and match and len(match[1]) == level:
            current = (match[2], item, [])
            groups.append(current)
        elif current is not None:
            current[2].append(item)
    return groups


def mermaid_types(lines):
    opening = None
    kind = ""
    for item in lines:
        if item[3] == "open" and FENCE.match(item[2])[2].lower() == "mermaid":
            opening = item
            kind = ""
        elif item[3] == "close" and opening is not None:
            yield opening, kind
            opening = None
        elif opening is not None and not kind and item[2].strip() and not item[2].lstrip().startswith("%%"):
            kind = item[2].strip().split()[0]
    if opening is not None:
        yield opening, ""


def cells(line):
    return [value.strip() for value in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def tables(lines):
    groups = []
    current = []
    for item in lines:
        if item[3] == "text" and item[2].strip().startswith("|"):
            current.append(item)
        else:
            if current:
                groups.append(current)
            current = []
    if current:
        groups.append(current)
    return groups


def local_target(root, origin, target):
    if re.match(r"^[a-zA-Z][\w+.-]*:", target) or target.startswith(("#", "//")):
        return None
    name = unquote(target.split("#", 1)[0])
    if not name:
        return None
    return (origin.parent / name).resolve().relative_to(root.resolve())


def links(root, lines):
    for item in lines:
        if item[3] != "text":
            continue
        for target in LINK.findall(item[2]):
            try:
                relative = local_target(root, item[0], target)
            except ValueError:
                relative = Path("/outside-repository")
            if relative is not None:
                yield item, relative


def architecture_files(root):
    return sorted((root / ENTRY.parent).rglob("*.md"))


def expand_section(root, lines, visited=None):
    """Expand linked architecture fragments at their reference position."""
    if visited is None:
        visited = {root / ENTRY}
    result = []
    for item in lines:
        result.append(item)
        for _, target in links(root, [item]):
            path = root / target
            if not target.is_relative_to(ENTRY.parent) or path.suffix != ".md":
                continue
            if path in visited or not path.is_file():
                continue
            result.extend(expand_section(root, read_lines(path), visited | {path}))
    return result


def code_target(root, item, value):
    match = LINK.fullmatch(value)
    try:
        if match:
            return local_target(root, item[0], match[1])
        if re.match(r"^https?://", value):
            return None
        return (root / value).resolve().relative_to(root.resolve())
    except ValueError:
        return Path("/outside-repository")


def code_paths(root, lines):
    for table in tables(lines):
        headers = cells(table[0][2])
        if "代码路径" not in headers:
            continue
        index = headers.index("代码路径")
        for item in table[2:]:
            row = cells(item[2])
            if index >= len(row) or not row[index]:
                yield item, Path("/missing-code-path")
                continue
            target = code_target(root, item, row[index].strip("\x60"))
            if target is not None:
                yield item, target


def application_paths(root):
    entry = root / ENTRY
    if not entry.is_file():
        return
    for name, _, lines in sections(read_lines(entry), 2):
        if name == "应用及服务设计":
            yield from code_paths(root, expand_section(root, lines))


def missing_targets(root):
    result = set()
    for path in architecture_files(root):
        result.update(target for _, target in links(root, read_lines(path))
                      if not target.is_absolute() and not (root / target).exists())
    result.update(target for _, target in application_paths(root)
                  if not target.is_absolute() and not (root / target).exists())
    return result


def missing_reference_change(root, paths):
    for target in missing_targets(root):
        for path in paths:
            if Path(path).is_relative_to(target):
                return True
    return False
