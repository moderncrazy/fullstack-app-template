"""Small deterministic Markdown subset; code fences do not define knowledge."""
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

from scripts.wiki.model import AC_HEADING, ID_REFERENCE

FENCE = re.compile(r"^\s{0,3}(\x60{3,}|~{3,})")
HEADING = re.compile(r"^\s{0,3}(#{1,6})\s+(.+?)\s*$")
LINK = re.compile(r"(?<!!)\[([^\]\n]+)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")


def prose(text):
    marker = ""
    length = 0
    result = []
    for line in text.splitlines():
        match = FENCE.match(line)
        if match:
            fence = match[1]
            if not marker:
                marker = fence[0]
                length = len(fence)
            elif fence[0] == marker and len(fence) >= length:
                marker = ""
            result.append("")
            continue
        if marker:
            result.append("")
        else:
            result.append(line)
    return "\n".join(result)


def headings(text):
    for number, line in enumerate(prose(text).splitlines(), 1):
        match = HEADING.match(line)
        if match:
            title = match[2].rstrip("#").strip()
            yield number, len(match[1]), title


def section_content(text):
    lines = prose(text).splitlines()
    result = {}
    markers = list(headings(text))
    for index, (number, level, title) in enumerate(markers):
        end = len(lines)
        for following, next_level, _ in markers[index + 1:]:
            if next_level <= level:
                end = following - 1
                break
        result.setdefault(title, []).append("\n".join(lines[number:end]).strip())
    return result


def acceptance_ids(page):
    result = []
    within = False
    for number, level, title in headings(page.body):
        if level == 2:
            within = title == "验收标准"
        if within and level == 3:
            match = AC_HEADING.match(title)
            if match:
                result.append("AC-" + match[1])
    return result


def links(text):
    for number, line in enumerate(prose(text).splitlines(), 1):
        for label, target in LINK.findall(line):
            yield number, label, target


def target_path(page, target, root):
    try:
        parsed = urlsplit(target)
    except ValueError:
        return None
    if parsed.scheme or parsed.netloc or not parsed.path:
        return None
    absolute = (root / page.path.parent / unquote(parsed.path)).resolve()
    if not absolute.is_relative_to(root.resolve()):
        return None
    return absolute.relative_to(root.resolve())


def label_ids(label):
    return {match[0] for match in ID_REFERENCE.findall(label)}


def explicit_ids(text):
    return list(ID_REFERENCE.findall(prose(text)))
