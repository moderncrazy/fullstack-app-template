"""Static SQL/Python physical type mappings; no application imports or execution."""
import ast

from pglast import ast as sql

from scripts.checks.python_rules import imported_aliases, qualified

SCALARS = {
    "int2": "int", "int4": "int", "int8": "int",
    "smallint": "int", "integer": "int", "bigint": "int",
    "text": "str", "varchar": "str", "bpchar": "str",
    "bool": "bool", "boolean": "bool", "numeric": "decimal.Decimal",
    "float4": "float", "float8": "float",
    "timestamp": "datetime.datetime", "timestamptz": "datetime.datetime",
    "date": "datetime.date", "time": "datetime.time", "interval": "datetime.timedelta",
    "uuid": "uuid.UUID", "bytea": "bytes", "jsonb": "json", "json": "json",
}
BUILTINS = {"int", "str", "bool", "float", "bytes", "list", "dict"}


def sql_type(node, context, enums):
    names = [part.sval for part in node.names]
    name = ".".join(names).removeprefix("pg_catalog.")
    mapped = SCALARS.get(name)
    if mapped is None and name.removeprefix("public.") in enums:
        mapped = "str"
    if mapped is None:
        raise ValueError(f"DB006: {context}: unsupported PostgreSQL type {name}; define an explicit mapping")
    if node.arrayBounds:
        return ("list", mapped)
    return mapped


def alias_map(tree):
    aliases = imported_aliases(tree)
    return aliases


def python_name(node, aliases):
    name = qualified(node, aliases)
    if name.startswith("builtins.") and name.split(".")[-1] in BUILTINS:
        return name.split(".")[-1]
    return name


def union_members(node, aliases):
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        return union_members(node.left, aliases) + union_members(node.right, aliases)
    if isinstance(node, ast.Subscript):
        name = python_name(node.value, aliases)
        if name == "typing.Optional":
            return union_members(node.slice, aliases) + [ast.Constant(value=None)]
        if name == "typing.Union" and isinstance(node.slice, ast.Tuple):
            members = []
            for item in node.slice.elts:
                members.extend(union_members(item, aliases))
            return members
    return [node]


def nullable_members(node, aliases):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        node = ast.parse(node.value, mode="eval").body
    members = union_members(node, aliases)
    nonnull = [item for item in members if not (isinstance(item, ast.Constant) and item.value is None)]
    return nonnull, len(nonnull) != len(members)


def json_shape(node, aliases):
    if isinstance(node, ast.Constant) and node.value is None:
        return True
    if isinstance(node, ast.BinOp) or isinstance(node, ast.Subscript):
        members = union_members(node, aliases)
        if len(members) > 1:
            return all(json_shape(item, aliases) for item in members)
    if isinstance(node, ast.Subscript):
        name = python_name(node.value, aliases)
        if name in {"list", "typing.List"}:
            return json_shape(node.slice, aliases)
        if name in {"dict", "typing.Dict"} and isinstance(node.slice, ast.Tuple):
            parts = node.slice.elts
            return len(parts) == 2 and python_name(parts[0], aliases) == "str" and json_shape(parts[1], aliases)
        return False
    return python_name(node, aliases) in {"str", "int", "float", "bool"}


def matches_type(node, expected, aliases):
    if expected == "json":
        return json_shape(node, aliases)
    if isinstance(expected, tuple):
        if not isinstance(node, ast.Subscript) or python_name(node.value, aliases) not in {"list", "typing.List"}:
            return False
        elements, _ = nullable_members(node.slice, aliases)
        return len(elements) == 1 and matches_type(elements[0], expected[1], aliases)
    if isinstance(node, ast.Subscript):
        return False
    return python_name(node, aliases) == expected


def validate_annotation(annotation, expected, nullable, aliases, context):
    members, optional = nullable_members(annotation, aliases)
    if nullable != optional:
        raise ValueError(f"DB007: {context}: DDL nullable={nullable}; DAO nullable={optional}")
    if expected == "json":
        valid = bool(members) and all(json_shape(item, aliases) for item in members)
    else:
        valid = len(members) == 1 and matches_type(members[0], expected, aliases)
    if not valid:
        raise ValueError(f"DB006: {context}: expected {expected}; got {ast.unparse(annotation)}")
