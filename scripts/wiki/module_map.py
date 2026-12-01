"""Business feature-to-Wiki mapping with explicit technical-module rationale."""
import yaml

from .documents import WIKI_ROOT, Issue, yaml_mapping
from .structure import path_type

MAP_PATH = WIKI_ROOT + "/module-map.yaml"
FEATURE_ROOTS = {"backend": "backend/app/features", "frontend": "frontend/src/features"}


def feature_names(root, side):
    directory = root / FEATURE_ROOTS[side]
    if not directory.is_dir():
        return set()
    return {path.name for path in directory.iterdir() if path.is_dir() and not path.name.startswith((".", "__"))}



def mapping(index):
    path = index.root / MAP_PATH
    if not path.exists():
        return {}
    return yaml_mapping(path.read_text(encoding="utf-8"))


def issue(message):
    return Issue("WIKI012", MAP_PATH, 1, message)


def active_modules(index):
    result = {}
    for identifier, doc in index.by_id.items():
        kind, name = path_type(doc.path)
        if kind == "module" and doc.status == "active":
            result[name.replace("-", "_")] = identifier
    return result


def side_map(data, side):
    entries = data.get(side, {})
    if not isinstance(entries, dict):
        raise ValueError("mapping side must be a mapping: " + side)
    return entries


def resolve_module(name, entries, active):
    if name not in entries:
        identifier = active.get(name.replace("-", "_"))
        if identifier:
            return identifier
        raise ValueError("unmapped business feature " + name)
    value = entries[name]
    if isinstance(value, str) and value in active.values():
        return value
    if isinstance(value, dict) and set(value) == {"technical"}:
        if isinstance(value["technical"], str) and value["technical"].strip():
            return None
    raise ValueError("invalid mapping for " + name)


def module_issues(index):
    try:
        data = mapping(index)
        if set(data) - set(FEATURE_ROOTS):
            raise ValueError("unexpected mapping side")
        active = active_modules(index)
        for side in FEATURE_ROOTS:
            yield from side_issues(index.root, side, side_map(data, side), active)
    except (ValueError, TypeError, yaml.YAMLError) as exc:
        yield issue(str(exc))


def side_issues(root, side, entries, active):
    names = feature_names(root, side)
    for name in entries.keys() - names:
        yield issue("stale mapping " + side + "/" + str(name))
    for name in sorted(names):
        try:
            resolve_module(name, entries, active)
        except ValueError as exc:
            yield issue(side + "/" + str(exc))
