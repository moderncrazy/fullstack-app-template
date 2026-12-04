import ast
import sys
from collections import Counter
from pathlib import Path

from pglast import ast as sql
from pglast import parse_sql
from pglast.parser import ParseError

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.database.ddl_metadata import schema_metadata
from scripts.database.type_mapping import alias_map, validate_annotation


def api_contract() -> None:
    import subprocess
    subprocess.run([sys.executable, "scripts/checks/api.py"], cwd=ROOT, check=True)


def table_name(schema: str | None, name: str) -> str:
    if not schema or schema == "public":
        return name
    return f"{schema}.{name}"


STRUCTURAL_ALTER = (
    "AT_AddColumn", "AT_DropColumn", "AT_AddInherit", "AT_DropInherit",
    "AT_AttachPartition", "AT_DetachPartition", "AT_AddOf", "AT_DropOf",
)


def check_namespace(statement: object, path: Path) -> None:
    if isinstance(statement, sql.VariableSetStmt) and (statement.name == "search_path" or statement.kind.name == "VAR_RESET_ALL"):
        raise ValueError(f"DB004: {path}: use explicit schema-qualified names instead of changing search_path")
    if isinstance(statement, sql.DropStmt) and statement.removeType.name == "OBJECT_SCHEMA":
        raise ValueError(f"DB004: {path}: DROP SCHEMA is not a final structure definition")
    if isinstance(statement, sql.RenameStmt) and statement.renameType.name == "OBJECT_SCHEMA":
        raise ValueError(f"DB004: {path}: declare final schema names explicitly")
    if isinstance(statement, sql.CreateSchemaStmt) and statement.schemaElts:
        raise ValueError(f"DB004: {path}: declare schema objects as separate statements")


def check_ddl_statement_kind(statement: object, path: Path) -> None:
    check_namespace(statement, path)
    if isinstance(statement, (sql.InsertStmt, sql.UpdateStmt, sql.DeleteStmt, sql.MergeStmt,
                              sql.SelectStmt, sql.CopyStmt, sql.TruncateStmt, sql.CallStmt)):
        raise ValueError(f"DB004: {path}: schema.sql is target DDL only; initialization DML belongs in seed.sql")
    if isinstance(statement, sql.CreateTableAsStmt) and statement.objtype.name == "OBJECT_TABLE":
        raise ValueError(f"DB004: {path}: CREATE TABLE must explicitly list final fields")
    if isinstance(statement, sql.RenameStmt) and statement.renameType.name in {"OBJECT_TABLE", "OBJECT_COLUMN"}:
        raise ValueError(f"DB004: {path}: declare final table and column names in CREATE TABLE")
    if isinstance(statement, sql.DropStmt) and statement.removeType.name == "OBJECT_TABLE":
        raise ValueError(f"DB004: {path}: DROP TABLE is not a final structure definition")
    if isinstance(statement, sql.AlterObjectSchemaStmt) and statement.objectType.name == "OBJECT_TABLE":
        raise ValueError(f"DB004: {path}: declare the final schema in CREATE TABLE")
    if isinstance(statement, (sql.DoStmt, sql.ExecuteStmt)):
        raise ValueError(f"DB004: {path}: dynamic DDL cannot define the final structure")


def check_create_table(statement: sql.CreateStmt, path: Path) -> None:
    if statement.inhRelations or statement.ofTypename or statement.partbound:
        raise ValueError(f"DB004: {path}: inherited or implicit table fields are not supported")
    if any(isinstance(item, sql.TableLikeClause) for item in statement.tableElts or ()):
        raise ValueError(f"DB004: {path}: LIKE does not explicitly list final table fields")


def check_final_ddl(statement: object, path: Path) -> None:
    check_ddl_statement_kind(statement, path)
    if isinstance(statement, sql.AlterTableStmt):
        for command in statement.cmds:
            if command.subtype.name.startswith(STRUCTURAL_ALTER):
                raise ValueError(f"DB004: {path}: declare the final field set in CREATE TABLE")
    if isinstance(statement, sql.CreateStmt):
        check_create_table(statement, path)


def schema_tables(path: Path) -> dict[str, Counter]:
    tables: dict[str, Counter] = {}
    for parsed in parse_sql(path.read_text()):
        statement = parsed.stmt
        check_final_ddl(statement, path)
        if not isinstance(statement, sql.CreateStmt):
            continue
        name = table_name(statement.relation.schemaname, statement.relation.relname)
        if name in tables:
            raise ValueError(f"DB001: {path}: duplicate table {name}")
        tables[name] = Counter(
            definition.colname for definition in statement.tableElts or () if isinstance(definition, sql.ColumnDef)
        )
    return tables


def dao_definition(cls: ast.ClassDef, path: Path) -> tuple[str, Counter] | None:
    fields: Counter = Counter()
    names = []
    for node in cls.body:
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            if node.target.id == "__tablename__":
                names.append(node.value)
            else:
                fields[node.target.id] += 1
        if isinstance(node, ast.Assign):
            if any(isinstance(target, ast.Name) and target.id == "__tablename__" for target in node.targets):
                names.append(node.value)
    if not names:
        return None
    if len(names) != 1 or not isinstance(names[0], ast.Constant) or not isinstance(names[0].value, str) or not names[0].value:
        raise ValueError(f"DB002: {path}:{cls.lineno}: expected one literal __tablename__")
    return names[0].value.removeprefix("public."), fields


def dao_tables(directory: Path) -> dict[str, Counter]:
    tables: dict[str, Counter] = {}
    for path in sorted(directory.rglob("*.py")):
        for cls in ast.walk(ast.parse(path.read_text())):
            if not isinstance(cls, ast.ClassDef):
                continue
            definition = dao_definition(cls, path)
            if definition is None:
                continue
            name, fields = definition
            if not path.is_relative_to(directory / "infrastructure/database/dao"):
                raise ValueError(f"DB005: {path}:{cls.lineno}: DAO must be in infrastructure/database/dao")
            if name in tables:
                raise ValueError(f"DB002: {path}:{cls.lineno}: duplicate DAO {name}")
            tables[name] = fields
    return tables


def validate_field_types(directory, metadata):
    for path in sorted((directory / "infrastructure/database/dao").rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        aliases = alias_map(tree)
        for cls in ast.walk(tree):
            if isinstance(cls, ast.ClassDef):
                validate_class_types(cls, path, metadata, aliases)


def validate_class_types(cls, path, metadata, aliases):
    definition = dao_definition(cls, path)
    if definition is None:
        return
    name, _ = definition
    for node in cls.body:
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id != "__tablename__":
            field = node.target.id
            expected, nullable = metadata[name][field]
            validate_annotation(node.annotation, expected, nullable, aliases, f"{path}:{node.lineno}: {name}.{field}")


def database_contract() -> None:
    schema = ROOT / "docs/design/database/schema.sql"
    tables = schema_tables(schema)
    directory = ROOT / "backend/app"
    mappings = dao_tables(directory)
    for name in sorted(tables.keys() | mappings.keys()):
        columns = tables.get(name)
        fields = mappings.get(name)
        if columns is None or fields is None or columns != fields or any(count != 1 for count in columns.values()):
            raise ValueError(f"DB003: {schema}: {name}: DDL {columns}; DAO {fields}")
    validate_field_types(directory, schema_metadata(schema))


def check_sql_syntax(root: Path = ROOT) -> None:
    paths = sorted(
        (*root.glob("docs/design/database/**/*.sql"), *root.glob("development/tasks/**/*.sql"))
    )
    for path in paths:
        try:
            parse_sql(path.read_text(encoding="utf-8"))
        except ParseError as exc:
            raise ValueError(f"{path.relative_to(root)}: invalid PostgreSQL syntax: {exc}") from exc


if __name__ == "__main__":
    try:
        if sys.argv[1] == "api":
            api_contract()
        elif sys.argv[1] == "syntax":
            check_sql_syntax()
        elif sys.argv[1] == "design":
            schema = ROOT / "docs/design/database/schema.sql"
            schema_tables(schema)
            schema_metadata(schema)
        else:
            database_contract()
    except ValueError as exc:
        sys.exit(str(exc))
