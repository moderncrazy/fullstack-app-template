"""Read the single OpenAPI 3.1 contract and validate local references."""
from dataclasses import dataclass

import yaml
from openapi_spec_validator import OpenAPIV31SpecValidator, validate

from scripts.wiki.documents import yaml_mapping


@dataclass(frozen=True)
class Issue:
    rule: str
    path: str
    message: str


def load_contract(path):
    try:
        data = yaml_mapping(path.read_text(encoding="utf-8"))
    except (OSError, TypeError, ValueError, yaml.YAMLError) as exc:
        raise ValueError("API002: invalid OpenAPI YAML: " + str(exc)) from exc
    return data


def pointer_part(value):
    return str(value).replace("~", "~0").replace("/", "~1")


def resolve_ref(document, reference):
    if not isinstance(reference, str) or not reference.startswith("#/"):
        raise ValueError("only local JSON Pointer references are allowed")
    node = document
    for part in reference[2:].split("/"):
        key = part.replace("~1", "/").replace("~0", "~")
        if isinstance(node, list):
            if not key.isdigit() or int(key) >= len(node):
                raise ValueError("unresolved reference " + reference)
            node = node[int(key)]
        elif isinstance(node, dict) and key in node:
            node = node[key]
        else:
            raise ValueError("unresolved reference " + reference)
    return node


def dereference(document, node):
    visited = set()
    while isinstance(node, dict) and "$ref" in node:
        reference = node["$ref"]
        if reference in visited:
            raise ValueError("cyclic direct reference " + reference)
        visited.add(reference)
        node = resolve_ref(document, reference)
    return node


def reference_issues(document, node, path=""):
    if isinstance(node, dict):
        if "$ref" in node:
            try:
                resolve_ref(document, node["$ref"])
            except (ValueError, TypeError) as exc:
                yield Issue("API002", path + "/$ref", str(exc))
        for key, value in node.items():
            yield from reference_issues(document, value, path + "/" + pointer_part(key))
    elif isinstance(node, list):
        for number, value in enumerate(node):
            yield from reference_issues(document, value, path + "/" + str(number))


def validate_document(document):
    version = document.get("openapi", "")
    if not isinstance(version, str) or not version.startswith("3.1."):
        yield Issue("API002", "/openapi", "OpenAPI version must be 3.1")
        return
    errors = list(reference_issues(document, document))
    if errors:
        yield from errors
        return
    try:
        validate(document, cls=OpenAPIV31SpecValidator)
    except Exception as exc:
        yield Issue("API002", "/", "invalid OpenAPI 3.1: " + str(exc))
