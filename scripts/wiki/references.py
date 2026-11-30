"""Resolve knowledge references and query their reverse relationships."""
from scripts.wiki.markdown import explicit_ids, label_ids, links, target_path


def linked_pages(page, pages, root):
    for line, label, target in links(page.body):
        path = target_path(page, target, root)
        if path is not None and path in pages:
            yield line, label, target, pages[path]


def references(page, pages, ids, root):
    found = {}
    for _, label, _, target in linked_pages(page, pages, root):
        if target.id and target.id in label_ids(label):
            found[target.id] = target
    for identifier, _ in explicit_ids(page.body):
        if identifier in ids and identifier != page.id:
            found[identifier] = ids[identifier]
    found.pop(page.id, None)
    return list(found.values())


def backlinks(page, pages, ids, root):
    result = []
    for source in pages.values():
        if not source.id or source.id == page.id:
            continue
        if page.id in {item.id for item in references(source, pages, ids, root)}:
            result.append(source)
    return result
