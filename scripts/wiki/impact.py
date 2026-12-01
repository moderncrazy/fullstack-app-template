"""Cycle-safe candidate traversal, with evidence for every reached object."""
from collections import defaultdict, deque
from dataclasses import asdict

import yaml

from .references import wiki_relationships, Reference
from .code_relations import records, code_edges, python_edges, frontend_edges, test_edges


def route_operations(root):
    path = root / "docs/design/api/openapi.yaml"
    if not path.is_file():
        return {}
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    result = {}
    for route, methods in data.get("paths", {}).items():
        for method, value in methods.items():
            if isinstance(value, dict) and isinstance(value.get("operationId"), str):
                result[(method.upper(), route)] = value["operationId"]
    return result


def relationships(index):
    edges, _ = wiki_relationships(index)
    edges.extend(python_edges(index.root))
    edges.extend(frontend_edges(index.root))
    edges.extend(code_edges(records(index.root), route_operations(index.root)))
    edges.extend(test_edges(index.root))
    # A field belongs to its containing table.
    for edge in list(edges):
        if edge.target.startswith("field:") and "." in edge.target:
            table = "table:" + edge.target[6:].rsplit(".", 1)[0]
            edges.append(Reference(edge.target, table, "table_field", edge.path, edge.line))
    return edges


def direct(edges, source, reverse=False):
    result = []
    for edge in edges:
        if reverse:
            if edge.target == source:
                result.append(asdict(edge))
        elif edge.source == source:
            result.append(asdict(edge))
    return result


def traverse(edges, source):
    adjacency = defaultdict(list)
    for edge in edges:
        adjacency[edge.source].append((edge.target, "forward", edge))
        adjacency[edge.target].append((edge.source, "reverse", edge))
    queue = deque([(source, [])])
    seen = {source}
    result = []
    while queue:
        node, trail = queue.popleft()
        for target, direction, edge in adjacency[node]:
            if target in seen:
                continue
            seen.add(target)
            evidence = {**asdict(edge), "direction": direction}
            path = trail + [evidence]
            result.append({"target": target, "relation": edge.kind, "path": path})
            # Index navigation is evidence, not a reason to expand unrelated siblings.
            if edge.kind != "index_entry" or direction == "forward":
                queue.append((target, path))
    return result
