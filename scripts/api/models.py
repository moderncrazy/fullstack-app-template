"""Check explicit route metadata and statically resolved request/response model ancestry."""
import ast

from scripts.checks.python_imports import load_modules, module_aliases, class_graph, local_symbols, dereference, qualified
from scripts.checks.python_dependencies import ancestors
from .documents import Issue
from .operations import PATH, TECHNICAL, HTTP, expected_id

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
    for node in module.tree.body:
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


def request_issues(node, method, identifier, location, aliases, symbols, graph):
    for arg in (*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs):
        if arg.arg != "request":
            continue
        name = model_name(arg.annotation, aliases, symbols)
        if name in {"fastapi.Request", "starlette.requests.Request"}:
            continue
        parent = BODY_BASE
        if method in {"get", "delete", "websocket"}:
            parent = QUERY_BASE
        expected = "".join(word.capitalize() for word in identifier.split("_")) + "Request"
        if name.split(".")[-1] != expected or not inherits(name, parent, graph):
            yield Issue("API007", location, "request must use " + expected + " inheriting " + parent.split(".")[-1])


def response_issues(raw, identifier, path, location, aliases, symbols, graph):
    if raw is None:
        yield Issue("API009", location, "response_model must be explicit")
        return
    if isinstance(raw, ast.Constant) and raw.value is None:
        # Media policy checks whether a non-JSON response is actually declared.
        return
    name = model_name(raw, aliases, symbols)
    expected = "".join(word.capitalize() for word in identifier.split("_")) + "Response"
    allowed = {expected, "EmptySuccessResponse"}
    if path in TECHNICAL:
        allowed.add("StatusResponse")
    if name.split(".")[-1] not in allowed or not inherits(name, SUCCESS_BASE, graph):
        yield Issue("API009", location, "response model must use the declared SuccessResponse specialization")


def inspect_route(module, node, call, method, prefix, aliases, symbols, graph):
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
    yield from response_issues(values.get("response_model"), identifier, path, location, aliases, symbols, graph)


def source_model_issues(root):
    modules = load_modules(root)
    graph = class_graph(modules)
    symbols = {}
    for module in modules.values():
        symbols.update(local_symbols(module, modules))
    for module in modules.values():
        aliases = module_aliases(module, modules)
        prefixes = router_prefixes(module, aliases)
        for node, call, method, prefix in route_decorators(module, prefixes):
            yield from inspect_route(module, node, call, method, prefix, aliases, symbols, graph)
