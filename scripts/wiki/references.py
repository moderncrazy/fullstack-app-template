"""Extract explicit Wiki references. No inference from prose is treated as proof."""
import re
from dataclasses import dataclass

from .documents import ID, LINK, WIKI_ROOT, Issue, local_target
from .structure import acceptance_ids, path_type

TECH = re.compile(r"(?<![\w])(?:operationId|table|field):[a-zA-Z_][\w.]*")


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
        return None, issues
    if other.identifier:
        if link_ids(label) != [other.identifier]:
            issues.append(Issue("WIKI007", document.path, number, "link label must name " + other.identifier))
        if fragment.upper().startswith("AC-") and fragment.upper() not in acceptance_ids(other):
            issues.append(Issue("WIKI011", document.path, number, "unknown AC " + fragment))
        return Reference(source_key(document), other.identifier, "wiki_link", document.path, number), issues
    return Reference(source_key(document), other.path, "wiki_link", document.path, number), issues


def explicit_references(index, document):
    for number, line in document.lines:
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
        if reference.kind == "wiki_link":
            links.setdefault(reference.path, set()).add(reference.target)
    return links


def owner_issues(index, links):
    for identifier, document in index.by_id.items():
        if document.status != "active":
            continue
        owner = owner_path(document)
        if identifier not in links.get(owner, set()):
            yield Issue("WIKI008", document.path, 1, "active knowledge missing from " + owner)
        parent = index.by_path.get(owner)
        if parent and parent.identifier and parent.status != "active":
            yield Issue("WIKI008", document.path, 1, "owner module is not active")


def status_issues(index, references):
    for reference in references:
        if reference.kind != "wiki_link":
            continue
        target = index.by_id.get(reference.target)
        source = index.by_path.get(reference.path)
        if target is None or target.status == "active" or source is None:
            continue
        if reference.path.endswith("/index.md") and source.status in {"", "active"}:
            yield Issue("WIKI009", reference.path, reference.line, "invalid index entry " + reference.target)
        elif source.status == "active":
            yield Issue("WIKI010", reference.path, reference.line, "active knowledge references " + reference.target)


def index_issues(index, references):
    yield from owner_issues(index, outgoing_links(references))
    yield from status_issues(index, references)
