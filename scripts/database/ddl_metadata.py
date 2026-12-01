"""Read explicit PostgreSQL column metadata from the final target DDL."""
from pglast import ast as sql
from pglast import parse_sql

from scripts.database.type_mapping import sql_type


def relation_name(relation):
    if relation.schemaname and relation.schemaname != "public":
        return relation.schemaname + "." + relation.relname
    return relation.relname


def constraint_kind(item):
    return item.contype.name


def primary_fields(items):
    fields = set()
    for item in items:
        if isinstance(item, sql.Constraint) and constraint_kind(item) == "CONSTR_PRIMARY":
            fields.update(key.sval for key in item.keys or ())
    return fields


def enum_names(statements):
    names = set()
    for item in statements:
        if isinstance(item, sql.CreateEnumStmt):
            name = ".".join(part.sval for part in item.typeName)
            names.add(name.removeprefix("public."))
    return names


def column_metadata(item, primary, context, enums):
    nonnull = item.colname in primary or bool(item.is_not_null)
    for constraint in item.constraints or ():
        if constraint_kind(constraint) in {"CONSTR_PRIMARY", "CONSTR_NOTNULL", "CONSTR_IDENTITY"}:
            nonnull = True
    return (sql_type(item.typeName, context, enums), not nonnull)


def apply_constraint(columns, constraint):
    for name in primary_fields([constraint]):
        if name in columns:
            columns[name] = (columns[name][0], False)


def apply_alter(columns, statement, enums, context):
    for command in statement.cmds:
        kind = command.subtype.name
        if kind == "AT_AddConstraint":
            apply_constraint(columns, command.def_)
        elif kind in {"AT_SetNotNull", "AT_DropNotNull"} and command.name in columns:
            columns[command.name] = (columns[command.name][0], kind == "AT_DropNotNull")
        elif kind == "AT_AlterColumnType" and command.name in columns:
            columns[command.name] = (sql_type(command.def_.typeName, context + "." + command.name, enums),
                                     columns[command.name][1])


def schema_metadata(path):
    statements = [entry.stmt for entry in parse_sql(path.read_text(encoding="utf-8"))]
    enums = enum_names(statements)
    tables = {}
    for statement in statements:
        if isinstance(statement, sql.CreateStmt):
            name = relation_name(statement.relation)
            items = statement.tableElts or ()
            primary = primary_fields(items)
            columns = {}
            for item in items:
                if isinstance(item, sql.ColumnDef):
                    columns[item.colname] = column_metadata(item, primary, name + "." + item.colname, enums)
            tables[name] = columns
        elif isinstance(statement, sql.AlterTableStmt):
            name = relation_name(statement.relation)
            if name in tables:
                apply_alter(tables[name], statement, enums, name)
    return tables
