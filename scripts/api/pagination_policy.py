"""Validate the page/cursor contract without imposing a database query strategy."""
from .documents import Issue, dereference

PAGE_META = {"page", "page_size", "total", "total_pages"}
CURSOR_META = {"next_cursor", "has_more", "page_size"}


def cursor_string(schema):
    kind = schema.get("type")
    if isinstance(kind, list) and set(kind) == {"string", "null"}:
        return True
    types = {part.get("type") for part in schema.get("anyOf", []) if isinstance(part, dict)}
    return types == {"string", "null"}


def pagination_mode(fields, location):
    if "cursor" in fields and "page" in fields:
        yield Issue("API014", location, "do not mix page and cursor pagination")
    if "cursor" in fields:
        cursor = fields["cursor"]
        if not cursor_string(cursor) or cursor.get("default") is not None or "page_size" not in fields:
            yield Issue("API014", location, "cursor must be nullable string with page_size")


def metadata_shape(document, raw, cursor):
    schema = dereference(document, raw)
    if not isinstance(schema, dict):
        return False
    fields = schema.get("properties", {})
    required = PAGE_META
    if cursor:
        required = CURSOR_META
    if not required <= set(schema.get("required", [])) or not required <= set(fields):
        return False
    for name in required:
        field = dereference(document, fields[name])
        if name == "next_cursor":
            if not cursor_string(field):
                return False
        elif name == "has_more":
            if field.get("type") != "boolean":
                return False
        elif field.get("type") != "integer":
            return False
    return True


def data_shape(document, raw, cursor):
    schema = dereference(document, raw)
    if not isinstance(schema, dict):
        return False
    fields = schema.get("properties", {})
    if not {"items", "pagination"} <= set(schema.get("required", [])):
        return False
    items = dereference(document, fields.get("items", {}))
    if items.get("type") != "array" or "items" not in items:
        return False
    return metadata_shape(document, fields.get("pagination", {}), cursor)


def paginated_responses(document, operation, fields, location):
    yield from pagination_mode(fields, location)
    if "page" not in fields and "cursor" not in fields:
        return
    for status in ("200", "202"):
        raw = operation.get("responses", {}).get(status)
        if raw is None:
            continue
        response = dereference(document, raw)
        schema = response.get("content", {}).get("application/json", {}).get("schema", {})
        envelope = dereference(document, schema)
        data = envelope.get("properties", {}).get("data", {})
        if not data_shape(document, data, "cursor" in fields):
            yield Issue("API014", location + "/responses/" + status, "paginated data must declare items and matching pagination metadata")
