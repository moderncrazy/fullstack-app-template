"""Check explicit route metadata and statically resolved request/response model ancestry."""
import ast

from scripts.checks.python_imports import load_modules, module_aliases, class_graph, local_symbols, dereference, qualified
from scripts.checks.python_dependencies import ancestors
from .documents import Issue, dereference as contract_ref
from .operations import PATH, TECHNICAL, HTTP

FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
ROUTE_METHODS = HTTP | {"websocket"}
QUERY_BASE = "app.infrastructure.schemas.requests.RequestQuery"
BODY_BASE = "app.infrastructure.schemas.requests.RequestBody"
SUCCESS_BASE = "app.infrastructure.schemas.responses.SuccessResponse"
EMPTY_RESPONSE = "app.infrastructure.schemas.responses.EmptySuccessResponse"


def literal_string(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return ""


def keywords(call):
    return {keyword.arg: keyword.value for keyword in call.keywords if keyword.arg}


def router_prefixes(module, aliases):
    result = {}
    for node in ast.walk(module.tree):
        if not isinstance(node, ast.Assign) or not isinstance(node.value, ast.Call):
            continue
        target = qualified(node.value.func, aliases)
        if target not in {"fastapi.APIRouter", "fastapi.FastAPI"}:
            continue
        prefix = literal_string(keywords(node.value).get("prefix"))
        for variable in node.targets:
            if isinstance(variable, ast.Name):
                result[variable.id] = prefix
    return result


def route_decorators(module, prefixes):
    for node in ast.walk(module.tree):
        if not isinstance(node, FUNCTIONS):
            continue
        for decorator in node.decorator_list:
            if not isinstance(decorator, ast.Call) or not isinstance(decorator.func, ast.Attribute):
                continue
            owner = decorator.func.value
            method = decorator.func.attr
            if isinstance(owner, ast.Name) and owner.id in prefixes and method in ROUTE_METHODS:
                yield node, decorator, method, prefixes[owner.id]


def route_path(call, prefix):
    raw = keywords(call).get("path")
    if call.args:
        raw = call.args[0]
    path = literal_string(raw)
    if not path:
        return ""
    return prefix + path


def route_location(module, node):
    return str(module.path) + ":" + str(node.lineno)


def path_owner_issues(module, path, location):
    match = PATH.fullmatch(path)
    if not match:
        if path not in TECHNICAL:
            yield Issue("API003", location, "route requires a literal fixed API path")
        return
    parts = module.name.split(".")
    if len(parts) < 4 or parts[:2] != ["app", "features"]:
        yield Issue("API003", location, "business route must belong to a feature API module")
        return
    if parts[2].replace("_", "-") != match.group(2):
        yield Issue("API003", location, "path module does not match owning feature")


def model_name(annotation, aliases, symbols):
    if isinstance(annotation, ast.Subscript):
        if qualified(annotation.value, aliases) in {"typing.Annotated", "typing_extensions.Annotated"}:
            if isinstance(annotation.slice, ast.Tuple) and annotation.slice.elts:
                annotation = annotation.slice.elts[0]
    return dereference(qualified(annotation, aliases), symbols)


def inherits(name, parent, graph):
    return name == parent or parent in ancestors(name, graph, set())


def annotation_markers(annotation, aliases):
    markers = set()
    if isinstance(annotation, ast.Subscript) and isinstance(annotation.slice, ast.Tuple):
        for metadata in annotation.slice.elts[1:]:
            if isinstance(metadata, ast.Call):
                markers.add(qualified(metadata.func, aliases))
    return markers


def request_exempt(arg, defaults, aliases, symbols):
    name = model_name(arg.annotation, aliases, symbols)
    if name in {"fastapi.Request", "starlette.requests.Request", "fastapi.Response", "starlette.responses.Response",
                "fastapi.WebSocket", "starlette.websockets.WebSocket", "fastapi.BackgroundTasks"}:
        return True
    markers = annotation_markers(arg.annotation, aliases)
    default = defaults.get(arg.arg)
    if isinstance(default, ast.Call):
        markers.add(qualified(default.func, aliases))
    return bool(markers & {"fastapi.Depends", "fastapi.Security", "fastapi.Header", "fastapi.File", "fastapi.Form"})


def argument_defaults(node):
    positional = (*node.args.posonlyargs, *node.args.args)
    result = {}
    for arg, default in zip(reversed(positional), reversed(node.args.defaults)):
        result[arg.arg] = default
    for arg, default in zip(node.args.kwonlyargs, node.args.kw_defaults):
        result[arg.arg] = default
    return result


def request_issues(node, method, identifier, location, aliases, symbols, graph):
    defaults = argument_defaults(node)
    parent = BODY_BASE
    if method in {"get", "delete", "websocket"}:
        parent = QUERY_BASE
    expected = "".join(word.capitalize() for word in identifier.split("_")) + "Request"
    for arg in (*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs):
        if request_exempt(arg, defaults, aliases, symbols):
            continue
        name = model_name(arg.annotation, aliases, symbols)
        if name.split(".")[-1] != expected or not inherits(name, parent, graph):
            yield Issue("API007", location, "request must use " + expected + " inheriting " + parent.split(".")[-1])


def response_issues(raw, identifier, path, location, aliases, symbols, graph, json_response=False):
    if raw is None:
        yield Issue("API009", location, "response_model must be explicit")
        return
    if isinstance(raw, ast.Constant) and raw.value is None:
        if json_response:
            yield Issue("API009", location, "JSON response requires an explicit response model")
        return
    name = model_name(raw, aliases, symbols)
    expected = "".join(word.capitalize() for word in identifier.split("_")) + "Response"
    allowed = {expected, "EmptySuccessResponse"}
    if path in TECHNICAL:
        allowed.add("StatusResponse")
    if name.split(".")[-1] not in allowed or not inherits(name, SUCCESS_BASE, graph):
        yield Issue("API009", location, "response model must use the declared SuccessResponse specialization")


def declares_json_success(document, path, method):
    if document is None:
        return False
    item = contract_ref(document, document.get("paths", {}).get(path, {}))
    operation = item.get(method, {})
    for status in ("200", "202"):
        response = contract_ref(document, operation.get("responses", {}).get(status, {}))
        if "application/json" in response.get("content", {}):
            return True
    return False


def inspect_route(module, node, call, method, prefix, aliases, symbols, graph, document):
    path = route_path(call, prefix)
    location = route_location(module, node)
    yield from path_owner_issues(module, path, location)
    if method == "websocket":
        return
    values = keywords(call)
    identifier = literal_string(values.get("operation_id"))
    if not identifier:
        yield Issue("API005", location, "explicit literal operation_id required")
    yield from request_issues(node, method, identifier, location, aliases, symbols, graph)
    json_response = declares_json_success(document, path, method)
    yield from response_issues(values.get("response_model"), identifier, path, location, aliases, symbols, graph, json_response)


def source_model_issues(root, document=None):
    modules = load_modules(root)
    graph = class_graph(modules)
    symbols = {}
    for module in modules.values():
        symbols.update(local_symbols(module, modules))
    for module in modules.values():
        aliases = module_aliases(module, modules)
        prefixes = router_prefixes(module, aliases)
        for node, call, method, prefix in route_decorators(module, prefixes):
            yield from inspect_route(module, node, call, method, prefix, aliases, symbols, graph, document)
