"""Extract named Python methods and statically known business entry points."""
import ast
from pathlib import Path

if __package__:
    from .python_imports import load_modules
    from .python_dependencies import explicit_exports
else:
    from python_imports import load_modules
    from python_dependencies import explicit_exports

FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
HTTP_METHODS = {"get", "post", "put", "delete", "patch", "head", "options", "api_route", "websocket"}
OTHER_ENTRIES = {"message_handler", "scheduled_job", "task", "command", "consumer", "subscribe"}


def doc_text(node):
    raw = ast.get_docstring(node, clean=False)
    if not raw:
        return ""
    indentation = node.body[0].col_offset
    lines = raw.splitlines()
    result = [lines[0].lstrip()]
    for line in lines[1:]:
        if line.startswith(" " * indentation):
            result.append(line[indentation:])
        else:
            result.append(line)
    return "\n".join(result)


def decorator_name(decorator):
    if isinstance(decorator, ast.Call):
        decorator = decorator.func
    if isinstance(decorator, ast.Attribute):
        return decorator.attr
    if isinstance(decorator, ast.Name):
        return decorator.id
    return ""


def is_entry(node, module, public, name):
    if name in public:
        return True
    if any(name.startswith(entry + ".") for entry in public) and not node.name.startswith("_"):
        return True
    for decorator in node.decorator_list:
        tag = decorator_name(decorator)
        if tag in OTHER_ENTRIES:
            return True
        if ".api." in module or module.endswith(".main"):
            if tag in HTTP_METHODS:
                return True
    return False


def extract_nodes(tree, module, public, prefix=""):
    for node in ast.iter_child_nodes(tree):
        if isinstance(node, ast.ClassDef):
            yield from extract_nodes(node, module, public, prefix + node.name + ".")
            continue
        if isinstance(node, FUNCTIONS):
            name = module + "." + prefix + node.name
            required = ""
            if is_entry(node, module, public, name):
                required = "@chain"
            yield {"name": name, "line": node.lineno, "text": doc_text(node), "required": required}
            yield from extract_nodes(node, module, public, prefix)
            continue
        yield from extract_nodes(node, module, public, prefix)


def python_records(root: Path):
    modules = load_modules(root)
    public = set()
    for module in modules.values():
        if module.package and module.name.startswith("app.features.") and len(module.name.split(".")) == 3:
            public.update(explicit_exports(module, modules).values())
    records = []
    for module in modules.values():
        for record in extract_nodes(module.tree, module.name, public):
            record["path"] = module.path.relative_to(root).as_posix()
            records.append(record)
    return records
