"""Extract explicit Wiki references. No inference from prose is treated as proof."""
import re
from dataclasses import dataclass

from .documents import ID, LINK, WIKI_ROOT, Issue, local_target, headings, section_at, section_bodies
from .structure import acceptance_ids, path_type

TECH = re.compile(r"(?<![A-Za-z0-9_])(?:operationId|table|field):[a-zA-Z_][\w.]*")


@dataclass(frozen=True)
class Reference:
    source: str
    target: str
    kind: str
    path: str
    line: int


def source_key(document):
    if document.identifier:
        return document.identifier
    return document.path


def link_ids(label):
    return ID.findall(label)


def linked_reference(index, document, number, label, target):
    path, fragment = local_target(index.root, document.path, target)
    if path is None:
        return None, []
    issues = []
    if not path or not (index.root / path).exists():
        issues.append(Issue("WIKI006", document.path, number, "missing or external local target " + target))
    other = index.by_path.get(path)
    if other is None:
        if link_ids(label):
            issues.append(Issue("WIKI007", document.path, number, "knowledge ID must link to a Wiki document"))
        return None, issues
    if other.identifier:
        if link_ids(label) != [other.identifier]:
            issues.append(Issue("WIKI007", document.path, number, "link label must name " + other.identifier))
        issues.extend(link_acceptance_issues(document, other, number, label, fragment))
        kind = "wiki_link"
        if is_index_entry(document, other, number):
            kind = "index_entry"
        return Reference(source_key(document), other.identifier, kind, document.path, number), issues
    return Reference(source_key(document), other.path, "wiki_link", document.path, number), issues


INDEX_SECTIONS = {"feature": "功能索引", "flow": "业务流程索引", "rule": "业务规则索引"}


def is_index_entry(document, target, number):
    if owner_path(target) != document.path:
        return False
    if document.path == WIKI_ROOT + "/index.md":
        return True
    kind, _ = path_type(target.path)
    return section_at(document, number) == INDEX_SECTIONS.get(kind)


def link_acceptance_issues(document, other, number, label, fragment):
    ids = acceptance_ids(other)
    for match in re.finditer(re.escape(other.identifier) + r"#(AC-\d+)", label):
        if match.group(1) not in ids:
            yield Issue("WIKI011", document.path, number, "unknown AC " + match.group(1))
    if fragment.upper().startswith("AC-"):
        anchor = re.match(r"(?i)AC-\d+", fragment)
        if anchor is None or anchor.group().upper() not in ids:
            yield Issue("WIKI011", document.path, number, "unknown AC " + fragment)


def plain_references(document, number, line):
    prose = LINK.sub("", line)
    for match in ID.finditer(prose):
        identifier = match.group()
        if identifier != document.identifier:
            yield Issue("WIKI007", document.path, number, "use relative Markdown link for " + identifier)
            continue
        ac = re.match(r"#(AC-\d+)", prose[match.end():])
        if ac and ac.group(1) not in acceptance_ids(document):
            yield Issue("WIKI011", document.path, number, "unknown AC " + ac.group(1))


def explicit_references(index, document):
    for number, line in document.lines:
        problems = list(plain_references(document, number, line))
        if problems:
            yield None, problems
        for match in LINK.finditer(line):
            reference, issues = linked_reference(index, document, number, *match.groups())
            if reference is not None:
                yield reference, issues
            elif issues:
                yield None, issues
        for value in TECH.findall(line):
            yield Reference(source_key(document), value, "contract", document.path, number), []


def wiki_relationships(index):
    references = []
    issues = []
    for document in index.documents:
        for reference, problems in explicit_references(index, document):
            issues.extend(problems)
            if reference:
                references.append(reference)
    return references, issues


def owner_path(document):
    kind, module = path_type(document.path)
    if module and kind != "module":
        return WIKI_ROOT + "/modules/" + module + "/index.md"
    return WIKI_ROOT + "/index.md"


def outgoing_links(references):
    links = {}
    for reference in references:
        if reference.kind == "index_entry":
            links.setdefault(reference.path, set()).add(reference.target)
    return links


def owner_issues(index, links):
    for identifier, document in index.by_id.items():
        owner = owner_path(document)
        parent = index.by_path.get(owner)
        if parent is None:
            yield Issue("WIKI004", document.path, 1, "missing owner index " + owner)
        if document.status != "active":
            continue
        if identifier not in links.get(owner, set()):
            yield Issue("WIKI008", document.path, 1, "active knowledge missing from " + owner)
        if parent and parent.identifier and parent.status != "active":
            yield Issue("WIKI008", document.path, 1, "owner module is not active")
        if parent and parent.identifier:
            yield from owner_section_issues(document, parent)


def owner_section_issues(document, parent):
    kind, _ = path_type(document.path)
    section = INDEX_SECTIONS.get(kind)
    bodies = section_bodies(parent).get(section, [])
    if section and (len(bodies) != 1 or not bodies[0]):
        yield Issue("WIKI005", parent.path, 1, "missing active knowledge index " + section)


def status_issues(index, references):
    for reference in references:
        if reference.kind not in {"wiki_link", "index_entry"}:
            continue
        target = index.by_id.get(reference.target)
        source = index.by_path.get(reference.path)
        if target is None or target.status == "active" or source is None:
            continue
        if reference.kind == "index_entry" and source.status in {"", "active"}:
            yield Issue("WIKI009", reference.path, reference.line, "invalid index entry " + reference.target)
        elif source.status == "active":
            yield Issue("WIKI010", reference.path, reference.line, "active knowledge references " + reference.target)


def index_issues(index, references):
    yield from owner_issues(index, outgoing_links(references))
    yield from status_issues(index, references)
