"""Deterministic Python syntax and business signature restrictions."""
import ast
import re

FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
SNAKE = re.compile(r"^_*[a-z][a-z0-9_]*_*$")
PASCAL = re.compile(r"^[A-Z][A-Za-z0-9]*$")
CONSTANT = re.compile(r"^[A-Z][A-Z0-9_]*$")
ANY = {"Any", "typing.Any", "typing_extensions.Any"}
GENERIC = {"dict", "list", "set", "tuple", "Dict", "List", "Set", "Tuple",
           "typing.Dict", "typing.List", "typing.Set", "typing.Tuple"}


def annotations(node):
    if isinstance(node, FUNCTIONS):
        for arg in (*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs):
            if arg.arg not in {"self", "cls"}:
                yield arg.arg, arg.annotation
        for arg in (node.args.vararg, node.args.kwarg):
            if arg is not None:
                yield arg.arg, arg.annotation
        yield "return", node.returns
    if isinstance(node, ast.AnnAssign):
        yield "annotation", node.annotation


def annotation_nodes(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        try:
            node = ast.parse(node.value, mode="eval").body
        except SyntaxError:
            return
    yield node
    for child in ast.iter_child_nodes(node):
        yield from annotation_nodes(child)


def invalid_annotation(node, aliases, qualified):
    if node is None:
        return False
    for child in annotation_nodes(node):
        if qualified(child, aliases) in ANY:
            return True
    if qualified(node, aliases) in GENERIC and not isinstance(node, ast.Subscript):
        return True
    return False


def function_name_ok(name):
    return bool(SNAKE.fullmatch(name) or re.fullmatch(r"__[a-z][a-z0-9_]*__", name))


def control_diagnostics(node):
    if isinstance(node, ast.Expr) and isinstance(node.value, ast.BoolOp):
        if any(isinstance(child, ast.Call) for child in ast.walk(node.value)):
            yield "PY009: do not hide side effects in short-circuit expressions"
    if isinstance(node, ast.ExceptHandler):
        if node.body and all(isinstance(child, ast.Pass) for child in node.body):
            yield "PY010: exception swallowed without handling"


def naming_diagnostics(node):
    if isinstance(node, FUNCTIONS) and not function_name_ok(node.name):
        yield "PY011: function names must be snake_case"
    if isinstance(node, ast.ClassDef) and not PASCAL.fullmatch(node.name):
        yield "PY011: class names must be PascalCase"
    if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
        if node.id != "_" and not any(pattern.fullmatch(node.id) for pattern in (SNAKE, PASCAL, CONSTANT)):
            yield "PY011: identifier must follow Python naming conventions"


def type_diagnostics(node, aliases, qualified, business):
    for label, annotation in annotations(node):
        if business and annotation is None:
            yield f"PY008: missing explicit type for {label}"
        elif invalid_annotation(annotation, aliases, qualified):
            yield f"PY008: use a concrete parameterized type for {label}"


def inspect_semantics(tree, aliases, qualified, business=False, application=False):
    for node in ast.walk(tree):
        line = getattr(node, "lineno", 0)
        yield from ((line, message) for message in control_diagnostics(node))
        if business or application:
            if isinstance(node, (ast.Name, ast.Attribute)) and qualified(node, aliases) in ANY:
                yield line, "PY008: explicit Any is forbidden in handwritten application code"
            yield from ((line, message) for message in naming_diagnostics(node))
            yield from ((line, message) for message in type_diagnostics(node, aliases, qualified, business))
