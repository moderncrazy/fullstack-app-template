"""Validate architecture structure and references, without interpreting design semantics."""
import re
import sys
from pathlib import Path

if __package__:
    from . import architecture_markdown as md
else:
    import architecture_markdown as md

REQUIRED = ("系统边界", "业务架构", "技术架构", "技术栈", "应用及服务设计",
            "系统拓扑", "基础设施及中间件资源清单")
INSTANCE = ("资源 ID", "资源类型", "产品及版本", "环境", "规格要求", "用途")
LOGICAL = ("所属资源 ID", "逻辑资源类型", "资源名称", "环境", "使用方", "权限要求", "用途")
NONE = "无相关资源。"
ROOT = Path(__file__).resolve().parents[2]


def diagnostic(item, rule, message):
    return f"{item[0]}:{item[1]}: ARCHDOC-{rule:03d}: {message}"


def section_index(lines, origin):
    index = {}
    errors = []
    for name, heading, body in md.sections(lines, 2):
        if name in REQUIRED and name in index:
            errors.append(diagnostic(heading, 2, "重复章节：" + name))
        index[name] = (heading, body)
    for name in REQUIRED:
        if name not in index:
            errors.append(diagnostic(origin, 2, "缺少章节：" + name))
    return index, errors


def graph_errors(name, heading, lines):
    diagrams = list(md.mermaid_types(lines))
    if not diagrams:
        return [diagnostic(heading, 3, "缺少 Mermaid 图：" + name)]
    return [diagnostic(item, 4, "需要 Mermaid flowchart")
            for item, kind in diagrams if kind not in {"flowchart", "graph"}]


def sequence_errors(heading, lines):
    errors = []
    diagrams = list(md.mermaid_types(lines))
    if not diagrams:
        errors.append(diagnostic(heading, 5, "缺少 Mermaid sequenceDiagram"))
    errors.extend(diagnostic(item, 5, "核心技术流程仅允许 sequenceDiagram")
                  for item, kind in diagrams if kind != "sequenceDiagram")
    for _, title, body in md.sections(lines, 3):
        if not list(md.mermaid_types(body)):
            errors.append(diagnostic(title, 5, "技术流程缺少时序图"))
    return errors


def no_resources(lines):
    prose = [item[2].strip() for item in lines if item[3] == "text" and item[2].strip()]
    return prose == [NONE]


def table_header_errors(table, headers):
    if tuple(md.cells(table[0][2])) != headers:
        return [diagnostic(table[0], 6, "资源表头不符合规范")]
    if len(table) < 2:
        return [diagnostic(table[0], 6, "资源表缺少分隔行")]
    separator = md.cells(table[1][2])
    if len(separator) != len(headers) or not all(re.fullmatch(r":?-{3,}:?", cell) for cell in separator):
        return [diagnostic(table[1], 6, "资源表分隔行不符合规范")]
    return []


def resource_table(heading, lines, headers):
    if no_resources(lines):
        return [], []
    groups = md.tables(lines)
    if len(groups) != 1:
        return [], [diagnostic(heading, 6, "需要一个固定结构资源表或无相关资源声明")]
    table = groups[0]
    errors = table_header_errors(table, headers)
    if errors:
        return [], errors
    rows = []
    if len(table) == 2:
        errors.append(diagnostic(heading, 7, "资源表没有记录；无资源时使用无相关资源声明"))
    for item in table[2:]:
        row = md.cells(item[2])
        if len(row) != len(headers) or not all(row):
            errors.append(diagnostic(item, 7, "资源字段缺失"))
        else:
            rows.append((item, row))
    return rows, errors


def environments(value):
    return [part.strip() for part in re.split("[、,，]", value)]


def instance_keys(rows):
    keys = set()
    errors = []
    for item, row in rows:
        envs = environments(row[3])
        if not all(envs):
            errors.append(diagnostic(item, 7, "环境标识为空"))
            continue
        for env in envs:
            key = (row[0], env)
            if key in keys:
                errors.append(diagnostic(item, 8, "资源 ID 与环境组合重复：" + "/".join(key)))
            keys.add(key)
    return keys, errors


def logical_errors(rows, keys):
    ids = {key[0] for key in keys}
    errors = []
    for item, row in rows:
        if row[0] not in ids:
            errors.append(diagnostic(item, 9, "实例资源 ID 不存在：" + row[0]))
            continue
        for env in environments(row[3]):
            if not env:
                errors.append(diagnostic(item, 7, "环境标识为空"))
            elif (row[0], env) not in keys:
                errors.append(diagnostic(item, 10, "逻辑资源环境超出实例环境：" + env))
    return errors


def resource_errors(heading, lines):
    if no_resources(lines):
        return []
    tables = {}
    errors = []
    for name, title, body in md.sections(lines, 3):
        if name in {"实例级资源", "逻辑级资源"}:
            if name in tables:
                errors.append(diagnostic(title, 6, "资源子章节重复：" + name))
            tables[name] = (title, body)
    for name in ("实例级资源", "逻辑级资源"):
        if name not in tables:
            errors.append(diagnostic(heading, 6, "缺少资源子章节：" + name))
    if len(tables) != 2:
        return errors
    instances, instance_issues = resource_table(*tables["实例级资源"], INSTANCE)
    logical, logical_issues = resource_table(*tables["逻辑级资源"], LOGICAL)
    keys, key_issues = instance_keys(instances)
    errors.extend(instance_issues + logical_issues + key_issues)
    errors.extend(logical_errors(logical, keys))
    return errors


def target_errors(root):
    errors = []
    for path in md.architecture_files(root):
        for item, target in md.links(root, md.read_lines(path)):
            if target.is_absolute() or not (root / target).exists():
                errors.append(diagnostic(item, 11, "本地引用不存在或超出仓库：" + str(target)))
    for item, target in md.application_paths(root):
        if target.is_absolute() or not (root / target).exists():
            errors.append(diagnostic(item, 12, "代码路径不存在或超出仓库：" + str(target)))
    return errors


def inspect(root):
    root = root.resolve()
    entry = root / md.ENTRY
    origin = (entry, 1, "", "text")
    if not entry.is_file():
        return [diagnostic(origin, 1, "架构入口不存在")]
    index, errors = section_index(md.read_lines(entry), origin)
    for name in ("技术架构", "系统拓扑"):
        if name in index:
            heading, lines = index[name]
            errors.extend(graph_errors(name, heading, md.expand_section(root, lines)))
    if "核心技术流程" in index:
        heading, lines = index["核心技术流程"]
        errors.extend(sequence_errors(heading, md.expand_section(root, lines)))
    if REQUIRED[-1] in index:
        heading, lines = index[REQUIRED[-1]]
        errors.extend(resource_errors(heading, md.expand_section(root, lines)))
    errors.extend(target_errors(root))
    return errors


def main():
    try:
        errors = inspect(ROOT)
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"ARCHDOC: 无法读取架构文档：{exc}", file=sys.stderr)
        return 1
    for error in errors:
        print(error, file=sys.stderr)
    if not errors:
        print("ARCHDOC-001–012: architecture document checks passed")
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
