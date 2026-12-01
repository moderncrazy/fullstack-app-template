"""Advisory detection of typical breaking HTTP contract changes."""
from .documents import Issue, dereference
from .operations import operations


def warning(path, message):
    return Issue("API021", path, message)


def operation_map(document):
    return {(path, method): (operation, item) for path, method, operation, item in operations(document)}


def parameter_map(document, operation, item):
    result = {}
    for raw in item.get("parameters", []) + operation.get("parameters", []):
        value = dereference(document, raw)
        result[(value.get("in"), value.get("name"))] = value
    return result


def constraint_warnings(before, after, location, request):
    for key in ("type", "format", "pattern"):
        if before.get(key) != after.get(key):
            yield warning(location, "changed schema " + key)
    old_enum = before.get("enum")
    new_enum = after.get("enum")
    if isinstance(old_enum, list) and isinstance(new_enum, list):
        old_values = set(map(str, old_enum))
        new_values = set(map(str, new_enum))
        if request and old_values - new_values:
            yield warning(location, "request enum narrowed")
        if not request and new_values - old_values:
            yield warning(location, "response enum expanded; check clients")
    if request:
        yield from tightened_bounds(before, after, location)


def tightened_bounds(before, after, location):
    for key in ("minimum", "exclusiveMinimum", "minLength", "minItems"):
        if key in after and (key not in before or after[key] > before[key]):
            yield warning(location, "request constraint tightened: " + key)
    for key in ("maximum", "exclusiveMaximum", "maxLength", "maxItems"):
        if key in after and (key not in before or after[key] < before[key]):
            yield warning(location, "request constraint tightened: " + key)


def schema_warnings(old, new, before, after, location, request, seen=None):
    if seen is None:
        seen = set()
    before = dereference(old, before)
    after = dereference(new, after)
    if not isinstance(before, dict) or not isinstance(after, dict):
        return
    identity = (id(before), id(after), request)
    if identity in seen:
        return
    seen.add(identity)
    yield from constraint_warnings(before, after, location, request)
    yield from object_warnings(old, new, before, after, location, request, seen)
    if "items" in before and "items" in after:
        yield from schema_warnings(old, new, before["items"], after["items"], location + "/items", request, seen)
    yield from composition_warnings(old, new, before, after, location, request, seen)


def composition_warnings(old, new, before, after, location, request, seen):
    for keyword in ("anyOf", "oneOf", "allOf"):
        old_branches = before.get(keyword, [])
        new_branches = after.get(keyword, [])
        if old_branches != new_branches:
            yield warning(location, "schema composition changed: " + keyword)
        for index, (left, right) in enumerate(zip(old_branches, new_branches)):
            yield from schema_warnings(old, new, left, right, location + "/" + keyword + "/" + str(index), request, seen)


def object_warnings(old, new, before, after, location, request, seen):
    old_props = before.get("properties", {})
    new_props = after.get("properties", {})
    for name in old_props.keys() - new_props.keys():
        yield warning(location + "/" + name, "field removed")
    old_required = set(before.get("required", []))
    new_required = set(after.get("required", []))
    changed = new_required - old_required
    if not request:
        changed = old_required - new_required
    for name in sorted(changed):
        yield warning(location + "/" + name, "required field contract changed")
    for name in sorted(old_props.keys() & new_props.keys()):
        yield from schema_warnings(old, new, old_props[name], new_props[name], location + "/" + name, request, seen)


def compare_parameters(old, new, previous, current, location):
    before = parameter_map(old, *previous)
    after = parameter_map(new, *current)
    for key in sorted(before.keys() - after.keys()):
        yield warning(location, "parameter removed: " + str(key))
    for key in sorted(after):
        value = after[key]
        prior = before.get(key)
        if value.get("required") and (prior is None or not prior.get("required")):
            yield warning(location, "required parameter added: " + str(key))
        if prior is not None:
            yield from schema_warnings(old, new, prior.get("schema", {}), value.get("schema", {}), location + "/" + str(key), True)


def compare_content(old, new, before, after, location, request):
    before = dereference(old, before)
    after = dereference(new, after)
    old_content = before.get("content", {})
    new_content = after.get("content", {})
    for media in old_content.keys() - new_content.keys():
        yield warning(location, "media type removed: " + media)
    for media in sorted(old_content.keys() & new_content.keys()):
        yield from schema_warnings(old, new, old_content[media].get("schema", {}), new_content[media].get("schema", {}), location + "/" + media, request)


def compare_operation(old, new, previous, current, location):
    yield from compare_parameters(old, new, previous, current, location)
    before = previous[0]
    after = current[0]
    if before.get("operationId") != after.get("operationId"):
        yield warning(location, "operationId changed")
    old_body = before.get("requestBody", {})
    new_body = after.get("requestBody", {})
    if new_body.get("required") and not old_body.get("required"):
        yield warning(location, "request body became required")
    yield from compare_content(old, new, old_body, new_body, location + "/requestBody", True)
    old_responses = before.get("responses", {})
    new_responses = after.get("responses", {})
    for code in old_responses.keys() - new_responses.keys():
        yield warning(location, "response status removed: " + str(code))
    for code in sorted(old_responses.keys() & new_responses.keys()):
        yield from compare_content(old, new, old_responses[code], new_responses[code], location + "/responses/" + code, False)
        if old_responses[code].get("x-error-codes") != new_responses[code].get("x-error-codes"):
            yield warning(location, "declared error codes changed for HTTP " + code)


def breaking_changes(old, new):
    previous = operation_map(old)
    current = operation_map(new)
    for path, method in sorted(previous.keys() - current.keys()):
        yield warning(method.upper() + " " + path, "operation removed")
    for path, method in sorted(previous.keys() & current.keys()):
        yield from compare_operation(old, new, previous[(path, method)], current[(path, method)], method.upper() + " " + path)
