"""Prevent ad hoc error identity allocation in application logic."""
import ast

from scripts.checks.python_imports import load_modules, module_aliases, qualified
from .documents import Issue

DEFINITION = "app.infrastructure.errors.definitions.ErrorDefinition"
BUSINESS = "app.infrastructure.errors.exceptions.BusinessError"
PUBLIC = "app.infrastructure.errors.definitions"


def registry_module(name):
    return name == PUBLIC or (name.startswith("app.features.") and name.endswith(".domain.errors"))


def allocation_issues(module, node, target):
    if target != DEFINITION:
        return
    if not registry_module(module.name):
        yield Issue("API012", str(module.path) + ":" + str(node.lineno), "allocate ErrorDefinition only in the error registry")
    elif not isinstance(node.func, ast.Name) or node.func.id != "ErrorDefinition":
        yield Issue("API012", str(module.path) + ":" + str(node.lineno), "registry must use explicit ErrorDefinition declarations")


def constructor_name(module, node, aliases):
    if isinstance(node.func, ast.Name) and node.func.id == "ErrorDefinition" and module.name == PUBLIC:
        return DEFINITION
    return qualified(node.func, aliases)


def business_error_issues(module, node, target):
    if target != BUSINESS:
        return
    value = None
    if node.args:
        value = node.args[0]
    else:
        for keyword in node.keywords:
            if keyword.arg == "definition":
                value = keyword.value
    if not isinstance(value, (ast.Name, ast.Attribute)):
        yield Issue("API012", str(module.path) + ":" + str(node.lineno), "BusinessError requires a named registered definition")


def error_source_issues(root):
    modules = load_modules(root)
    for module in modules.values():
        aliases = module_aliases(module, modules)
        for node in ast.walk(module.tree):
            if isinstance(node, ast.Call):
                target = constructor_name(module, node, aliases)
                yield from allocation_issues(module, node, target)
                yield from business_error_issues(module, node, target)
