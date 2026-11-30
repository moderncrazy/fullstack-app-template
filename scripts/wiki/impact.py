"""Deterministic impact candidates, without persisting a dependency graph."""
from collections import deque
from dataclasses import replace

from scripts.wiki.markdown import headings
from scripts.wiki.model import summary
from scripts.wiki.references import references

NAVIGATION_SECTIONS = {"功能索引", "业务流程索引", "业务规则索引"}


def module_sections(page):
    """Split by actual heading boundaries, not repeated text fragments."""
    navigation = []
    business = []
    markers = {number: (level, title) for number, level, title in headings(page.body)}
    in_navigation = False
    for number, line in enumerate(page.body.splitlines(), 1):
        marker = markers.get(number)
        if marker and marker[0] <= 2:
            in_navigation = marker[0] == 2 and marker[1] in NAVIGATION_SECTIONS
        if in_navigation:
            navigation.append(line)
        else:
            business.append(line)
    return "\n".join(navigation), "\n".join(business)


def navigation_body(page):
    if page.kind == "root":
        return page.body
    if page.kind == "module":
        return module_sections(page)[0]
    return ""


def business_body(page):
    if page.kind == "module":
        return module_sections(page)[1]
    return page.body


def active_nodes(target, ids, status):
    return {
        identifier: page for identifier, page in ids.items()
        if status == "all" or page.status == "active" or identifier == target.id
    }


def dependency_graph(nodes, pages, root):
    graph = {}
    reverse = {identifier: set() for identifier in nodes}
    for identifier, page in nodes.items():
        source = replace(page, body=business_body(page))
        targets = {item.id for item in references(source, pages, nodes, root) if item.id in nodes}
        graph[identifier] = targets
        for dependency in targets:
            reverse[dependency].add(identifier)
    return graph, reverse


def shortest_paths(graph, target):
    paths = {target: [target]}
    queue = deque([target])
    while queue:
        current = queue.popleft()
        for neighbor in sorted(graph[current]):
            if neighbor in paths:
                continue
            paths[neighbor] = [*paths[current], neighbor]
            queue.append(neighbor)
    paths.pop(target)
    return paths


def classify(paths, nodes):
    direct = []
    indirect = []

    def order(identifier):
        return len(paths[identifier]), identifier

    for identifier in sorted(paths, key=order):
        path = paths[identifier]
        item = {**summary(nodes[identifier]), "distance": len(path) - 1, "via": path}
        if len(path) == 2:
            direct.append(item)
        else:
            indirect.append(item)
    return direct, indirect


def navigation_indexes(target, pages, nodes, root):
    result = []
    for page in pages.values():
        if page.path == target.path:
            continue
        if page.kind == "root" and page.path.name != "index.md":
            continue
        if page.id and page.id not in nodes:
            continue
        source = replace(page, body=navigation_body(page))
        if target.id in {item.id for item in references(source, pages, nodes, root)}:
            origin = page.id or page.path.as_posix()
            result.append({**summary(page), "distance": 1, "via": [target.id, origin]})
    return result


def analyze(target, pages, ids, root, status="active"):
    nodes = active_nodes(target, ids, status)
    graph, reverse = dependency_graph(nodes, pages, root)
    direct, indirect = classify(shortest_paths(graph, target.id), nodes)
    dependents, indirect_dependents = classify(shortest_paths(reverse, target.id), nodes)
    return {
        "target": summary(target),
        "status_scope": status,
        "direct_references": direct,
        "indirect_references": indirect,
        "direct_dependents": dependents,
        "indirect_dependents": indirect_dependents,
        "navigation_indexes": navigation_indexes(target, pages, nodes, root),
    }
