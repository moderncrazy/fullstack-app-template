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


def adjacency_for(edges):
    adjacency = defaultdict(list)
    navigation = defaultdict(list)
    for edge in sorted(edges, key=edge_order):
        graph = adjacency
        if edge.kind == "index_entry":
            graph = navigation
        graph[edge.source].append((edge.target, "forward", edge))
        graph[edge.target].append((edge.source, "reverse", edge))
    return adjacency, navigation


def edge_order(edge):
    return edge.source, edge.target, edge.kind, edge.path, edge.line


def candidate(target, direction, edge, trail):
    evidence = {**asdict(edge), "direction": direction}
    path = trail + [evidence]
    return {"target": target, "relation": edge.kind, "path": path}


def traverse(edges, source):
    adjacency, navigation = adjacency_for(edges)
    queue = deque([(source, [])])
    seen = {source}
    result = []
    reached = []
    while queue:
        node, trail = queue.popleft()
        reached.append((node, trail))
        for target, direction, edge in adjacency[node]:
            if target in seen:
                continue
            seen.add(target)
            item = candidate(target, direction, edge, trail)
            result.append(item)
            queue.append((target, item["path"]))
    # Index entries are terminal evidence, not business propagation edges.
    for node, trail in reached:
        for target, direction, edge in navigation[node]:
            if target in seen:
                continue
            seen.add(target)
            result.append(candidate(target, direction, edge, trail))
    return result
