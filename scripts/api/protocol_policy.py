"""Protocol-specific constraints; no runtime storage, task or message system."""
from .documents import Issue, dereference
from .operations import operations


def binary_field(document, raw):
    schema = dereference(document, raw)
    if not isinstance(schema, dict):
        return False
    if schema.get("format") == "binary":
        return True
    if schema.get("type") == "array":
        return binary_field(document, schema.get("items", {}))
    return False


def multipart_names(document):
    names = set()
    for _, _, operation, _ in operations(document):
        body = dereference(document, operation.get("requestBody", {}))
        raw = body.get("content", {}).get("multipart/form-data", {}).get("schema", {})
        if isinstance(raw, dict):
            reference = raw.get("$ref", "")
            if reference.startswith("#/components/schemas/"):
                names.add(reference.split("/")[-1])
    return names


def multipart_issues(document, operation, location):
    body = dereference(document, operation.get("requestBody", {}))
    declaration = body.get("content", {}).get("multipart/form-data")
    if declaration is None:
        return
    schema = dereference(document, declaration.get("schema", {}))
    fields = schema.get("properties", {})
    if not any(binary_field(document, field) for field in fields.values()):
        yield Issue("API018", location, "multipart upload requires a declared binary file")
    for status in ("200", "202"):
        raw = operation.get("responses", {}).get(status)
        if raw is None:
            continue
        response = dereference(document, raw)
        if set(response.get("content", {})) != {"application/json"}:
            yield Issue("API018", location, "multipart upload success must use JSON")


def transfer_issues(document, code, method, media, declaration, response, headers, location):
    if media == "application/json":
        return
    if code != 200:
        yield Issue("API018", location, "non-JSON transfer must have HTTP 200")
    if media == "text/event-stream":
        if method not in {"get", "post"} or "cache-control" not in headers:
            yield Issue("API018", location, "SSE requires GET/POST and Cache-Control")
        return
    download = response.get("x-response-kind") == "download" or "content-disposition" in headers
    if binary_field(document, declaration.get("schema", {})) and response.get("x-response-kind") != "stream":
        download = True
    if download and (method != "get" or "content-disposition" not in headers):
        yield Issue("API018", location, "file download requires GET and Content-Disposition")
