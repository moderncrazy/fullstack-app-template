"""Deterministic Wiki path, metadata, required sections and AC validation."""
import re

from .documents import WIKI_ROOT, ROOT_PAGES, SLUG, AC, Issue, headings, section_at, section_bodies

TYPES = {
    "feature": "FEAT", "flow": "FLOW", "rule": "RULE", "decision": "DEC", "module": "MOD",
}
SECTIONS = {
    "module": ("模块职责", "业务边界", "功能索引"),
    "feature": ("功能目标", "触发条件", "业务流程", "异常及边界场景", "验收标准"),
    "flow": ("流程目标", "参与角色或模块", "触发条件", "流程定义", "分支及异常流程", "结束条件", "验收标准", "关联知识"),
    "rule": ("规则目标", "适用范围", "触发条件", "规则定义", "业务约束", "结果及例外"),
    "decision": ("决策背景", "待解决问题", "备选方案", "最终决策", "决策依据", "影响范围"),
}
PLURAL = {"features": "feature", "rules": "rule", "flows": "flow", "decisions": "decision"}


def path_type(path):
    parts = path.removeprefix(WIKI_ROOT + "/").split("/")
    if len(parts) == 1 and parts[0] in ROOT_PAGES:
        return "root", None
    if len(parts) == 3 and parts[0] == "modules" and parts[2] == "index.md":
        if re.fullmatch(SLUG, parts[1]):
            return "module", parts[1]
    if len(parts) == 4 and parts[0] == "modules":
        if parts[2] in {"features", "rules", "flows"} and re.fullmatch(SLUG, parts[1]):
            if re.fullmatch(SLUG + r"\.md", parts[3]):
                return PLURAL[parts[2]], parts[1]
    if len(parts) == 2 and parts[0] in {"rules", "flows", "decisions"}:
        if re.fullmatch(SLUG + r"\.md", parts[1]):
            return PLURAL[parts[0]], None
    return "", None


def valid_identifier(identifier, kind):
    if not isinstance(identifier, str) or not isinstance(kind, str):
        return False
    if kind == "module":
        return bool(re.fullmatch(r"MOD-[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*", identifier))
    if kind == "decision":
        return bool(re.fullmatch(r"DEC-\d{3,}", identifier))
    if kind in TYPES:
        return bool(re.fullmatch(TYPES[kind] + r"-[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*-\d{3,}", identifier))
    return False


def metadata_issues(document, kind, module):
    data = document.metadata
    if not valid_identifier(data.get("id"), kind):
        yield Issue("WIKI003", document.path, 1, "ID does not match knowledge type")
    if data.get("type") != kind:
        yield Issue("WIKI004", document.path, 1, "type does not match directory")
    if data.get("status") not in ("draft", "active", "deprecated"):
        yield Issue("WIKI004", document.path, 1, "invalid status")
    if module is None:
        if "module" in data:
            yield Issue("WIKI004", document.path, 1, "global knowledge must omit module")
    elif data.get("module") != module:
        yield Issue("WIKI004", document.path, 1, "module does not match directory")


def acceptance_ids(document):
    result = {}
    for number, level, title in headings(document):
        name = title.split()[0]
        if level == 3 and section_at(document, number) == "验收标准" and AC.fullmatch(name):
            result.setdefault(name, []).append(number)
    return result


def acceptance_issues(document, kind):
    found = acceptance_ids(document)
    for name, positions in found.items():
        if len(positions) > 1:
            yield Issue("WIKI011", document.path, positions[1], "duplicate " + name)
    for number, level, title in headings(document):
        name = title.split()[0]
        if not name.startswith("AC-"):
            continue
        if not AC.fullmatch(name) or level != 3 or section_at(document, number) != "验收标准":
            yield Issue("WIKI011", document.path, number, "invalid AC heading or placement " + name)
    if kind in {"feature", "flow"} and not found:
        yield Issue("WIKI011", document.path, 1, "missing numbered acceptance criteria")


def section_issues(document, kind):
    sections = section_bodies(document)
    if not any(level == 1 for _, level, _ in headings(document)):
        yield Issue("WIKI005", document.path, 1, "missing title heading")
    for section in SECTIONS.get(kind, ()):
        bodies = sections.get(section, [])
        if len(bodies) != 1 or not bodies[0]:
            yield Issue("WIKI005", document.path, 1, "missing, empty or duplicate section " + section)


def structure_issues(document):
    kind, module = path_type(document.path)
    if not kind:
        yield Issue("WIKI001", document.path, 1, "invalid knowledge path")
        return
    yield from section_issues(document, kind)
    if kind != "root":
        yield from metadata_issues(document, kind, module)
        yield from acceptance_issues(document, kind)
