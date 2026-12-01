"""Protocol-aware OpenAPI schema and response policy."""
import re

from .documents import Issue, dereference
from .operations import operations, TECHNICAL, FIELD
from .pagination_policy import paginated_responses
from .protocol_policy import multipart_names, multipart_issues, transfer_issues
from .request_policy import input_shape_issues, query_shape_issues
from .output_policy import output_shape_issues, component_name_valid, enum_branches

ERROR_STATUS = {400, 401, 403, 404, 405, 409, 413, 415, 422, 429, 500, 502, 503, 504}
ENVELOPE = {"code", "data", "error", "message"}
PASCAL = re.compile(r"^[A-Z][A-Za-z0-9]*$")
EXACT_FORMATS = {"bigint-id", "decimal", "date-time", "date", "time", "uuid"}
PAGE_FIELDS = {"page", "page_size", "cursor"}


def error(rule, path, message):
    return Issue(rule, path, message)


def property_issues(name, schema, location):
    if not FIELD.fullmatch(name):
        yield error("API008", location, "field must use snake_case")
    kind = schema.get("type")
    exact = schema.get("format") in EXACT_FORMATS
    bigint_identifier = schema.get("format") == "int64" and (name == "id" or name.endswith("_id"))
    if (exact or bigint_identifier) and kind != "string":
        yield error("API016", location, "exact or temporal type must use string")
    enum = schema.get("enum")
    if isinstance(enum, list):
        if any(not isinstance(value, str) or not FIELD.fullmatch(value) for value in enum):
            yield error("API016", location, "business enum values must be snake_case strings")


def schema_fields(schema, location):
    if not isinstance(schema, dict):
        return
    yield from property_issues("value", schema, location)
    for name, field in schema.get("properties", {}).items():
        if not isinstance(field, dict):
            continue
        path = location + "/" + name
        yield from property_issues(name, field, path)
        yield from schema_fields(field, path)
    for key in ("anyOf", "oneOf", "allOf"):
        for child in schema.get(key, []):
            yield from schema_fields(child, location + "/" + key)
    if "items" in schema:
        yield from schema_fields(schema["items"], location + "/items")


def component_issues(document):
    multipart = multipart_names(document)
    for name, schema in document.get("components", {}).get("schemas", {}).items():
        location = "/components/schemas/" + name
        if not component_name_valid(name, schema, multipart):
            yield error("API006", location, "component name must use PascalCase")
        yield from schema_fields(schema, location)


def schema_ref_name(raw):
    if isinstance(raw, dict):
        ref = raw.get("$ref", "")
        if ref.startswith("#/components/schemas/"):
            return ref.split("/")[-1]
    return ""


def model_prefix(operation):
    return "".join(word.capitalize() for word in operation.get("operationId", "").split("_"))


def required_envelope(schema):
    if not isinstance(schema, dict):
        return False
    return set(schema.get("properties", {})) == ENVELOPE and set(schema.get("required", [])) == ENVELOPE


def success_shape(schema):
    if not required_envelope(schema):
        return False
    fields = schema["properties"]
    return (fields["code"].get("type") == "integer" and fields["code"].get("const") == 0
            and fields["error"].get("type") == "null" and fields["message"].get("type") == "string")


def failure_shape(document, schema):
    if not required_envelope(schema):
        return False
    fields = schema["properties"]
    if fields["code"].get("type") != "integer" or fields["data"].get("type") != "null":
        return False
    if fields["code"].get("minimum") != 100001 or fields["code"].get("maximum") != 999999:
        return False
    detail = dereference(document, fields["error"])
    return fields["message"].get("type") == "string" and error_detail_shape(document, detail)


def error_detail_shape(document, detail):
    if detail.get("type") != "object":
        return False
    properties = detail.get("properties", {})
    if set(properties) != {"type", "fields"} or set(detail.get("required", [])) != {"type", "fields"}:
        return False
    if properties["type"].get("type") != "string":
        return False
    fields = dereference(document, properties["fields"])
    branches = fields.get("anyOf", [])
    kinds = {item.get("type") for item in branches if isinstance(item, dict)}
    return kinds == {"array", "null"}


def response_json_issues(document, path, operation, code, raw, location):
    schema = dereference(document, raw)
    if 200 <= code < 300:
        if not success_shape(schema):
            yield error("API010", location, "success response must contain exact four-field envelope")
        else:
            yield from output_shape_issues(document, schema["properties"]["data"], location + "/data", set())
        allowed = {model_prefix(operation) + "Response", "EmptySuccessResponse"}
        if path in TECHNICAL:
            allowed.add("StatusResponse")
        if schema_ref_name(raw) not in allowed:
            yield error("API009", location, "unexpected success response model")
    elif code >= 400:
        if schema_ref_name(raw) != "ErrorResponse" or not failure_shape(document, schema):
            yield error("API010", location, "failure response must use ErrorResponse envelope")


def single_response_issues(document, path, method, operation, status, raw):
    location = method.upper() + " " + path + "/responses/" + status
    if not status.isdigit():
        yield error("API011", location, "responses must declare explicit status codes")
        return
    code = int(status)
    if code not in ERROR_STATUS | {200, 202}:
        yield error("API011", location, "status code outside confirmed API policy")
    response = dereference(document, raw)
    headers = {name.lower() for name in response.get("headers", {})}
    if "x-request-id" not in headers:
        yield error("API011", location, "missing X-Request-ID response header")
    content = response.get("content", {})
    if not content:
        yield error("API010", location, "response must declare content")
    for media, declaration in content.items():
        if media == "application/json":
            yield from response_json_issues(document, path, operation, code, declaration.get("schema", {}), location)
        else:
            yield from transfer_issues(document, code, method, media, declaration, response, headers, location)


def json_request_issues(document, operation, body, location):
    content = body.get("content", {})
    if "application/json" not in content:
        return
    raw = content["application/json"].get("schema", {})
    schema = dereference(document, raw)
    if schema_ref_name(raw) != model_prefix(operation) + "Request":
        yield error("API007", location, "expected independent Request schema")
    yield from input_shape_issues(document, schema, location, set())
    yield from query_policy(schema.get("properties", {}), location)


def integer_parameter(schema, default, minimum, maximum=None):
    if schema.get("type") != "integer" or schema.get("default") != default:
        return False
    if schema.get("minimum") != minimum:
        return False
    if maximum is not None and schema.get("maximum") != maximum:
        return False
    return True


def query_policy(fields, location):
    if "page" in fields:
        if not integer_parameter(fields["page"], 1, 1) or "page_size" not in fields:
            yield error("API014", location, "page must default to 1 and accompany page_size")
    if "page_size" in fields:
        if not integer_parameter(fields["page_size"], 20, 1, 100):
            # A business-specific maximum must be explicitly explained.
            if not fields["page_size"].get("description") or not integer_parameter(fields["page_size"], 20, 1):
                yield error("API014", location, "invalid page_size policy")
            elif not isinstance(fields["page_size"].get("maximum"), int) or fields["page_size"]["maximum"] < 1:
                yield error("API014", location, "page_size must have a positive maximum")
    if "sort_by" in fields:
        schema = fields["sort_by"]
        if not enum_branches(schema):
            yield error("API015", location, "sort_by must declare allowed string values")
    if "sort_order" in fields and enum_branches(fields["sort_order"]) != {"asc", "desc"}:
        yield error("API015", location, "sort_order must be asc/desc")


def operation_schema_issues(document, path, method, operation, item):
    location = method.upper() + " " + path
    fields = {}
    for raw in item.get("parameters", []) + operation.get("parameters", []):
        param = dereference(document, raw)
        if param.get("in") == "query":
            fields[param["name"]] = dereference(document, param.get("schema", {}))
            yield from query_shape_issues(document, param, location + "/parameters/" + param["name"])
            yield from schema_fields(fields[param["name"]], location + "/parameters/" + param["name"])
    yield from query_policy(fields, location)
    if "requestBody" in operation:
        body = dereference(document, operation["requestBody"])
        yield from json_request_issues(document, operation, body, location)
        raw = body.get("content", {}).get("application/json", {}).get("schema", {})
        fields.update(dereference(document, raw).get("properties", {}))
    yield from paginated_responses(document, operation, fields, location)
    yield from multipart_issues(document, operation, location)
    responses = operation.get("responses", {})
    if not {"200", "202"} & set(responses):
        yield error("API011", location, "missing successful response")
    for status, raw in responses.items():
        yield from single_response_issues(document, path, method, operation, status, raw)


def schema_issues(document):
    yield from component_issues(document)
    for path, method, operation, item in operations(document):
        yield from operation_schema_issues(document, path, method, operation, item)
