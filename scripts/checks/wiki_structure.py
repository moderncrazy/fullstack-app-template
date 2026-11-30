"""Validate page sections, ACs, directory ownership and active indexes."""
from pathlib import Path
from collections import Counter

from scripts.wiki.model import Problem
from scripts.wiki.markdown import acceptance_ids, label_ids, section_content
from scripts.wiki.references import linked_pages

REQUIRED = {
    "module": ("模块职责", "业务边界", "功能索引"),
    "feature": ("功能目标", "触发条件", "业务流程", "异常及边界场景", "验收标准"),
    "flow": ("流程目标", "参与角色或模块", "触发条件", "流程定义", "分支及异常流程", "结束条件", "验收标准", "关联知识"),
    "rule": ("规则目标", "适用范围", "触发条件", "规则定义", "业务约束", "结果及例外"),
    "decision": ("决策背景", "待解决问题", "备选方案", "最终决策", "决策依据", "影响范围"),
}
INDEX_SECTIONS = {"功能索引", "业务流程索引", "业务规则索引"}
INDEX_SECTION = {"feature": "功能索引", "flow": "业务流程索引", "rule": "业务规则索引"}


def section_errors(page):
    if page.kind == "root":
        return
    sections = section_content(page.body)
    for name in REQUIRED[page.kind]:
        bodies = sections.get(name, [])
        if len(bodies) != 1 or not bodies[0].strip():
            yield Problem(page.path, "WIKI005", "missing, empty or duplicate required section: " + name)


def acceptance_errors(page):
    if page.kind not in {"feature", "flow"}:
        return
    acs = acceptance_ids(page)
    if not acs:
        yield Problem(page.path, "WIKI006", "missing numbered acceptance criteria")
    for identifier, count in Counter(acs).items():
        if count > 1:
            yield Problem(page.path, "WIKI006", "duplicate acceptance ID " + identifier)


def module_index(page):
    if page.module is not None and page.kind != "module":
        return Path("modules") / page.module / "index.md"
    return Path("index.md")


def index_targets(index, pages, root, section=None):
    if section is not None:
        from dataclasses import replace
        content = section_content(index.body).get(section, [])
        index = replace(index, body="\n".join(content))
    for _, label, _, target in linked_pages(index, pages, root):
        if target.id in label_ids(label):
            yield target


def owner_errors(page, pages, root):
    if page.kind == "root":
        return
    index_path = module_index(page)
    owner = pages.get(index_path)
    if owner is None:
        yield Problem(page.path, "WIKI003", "missing owner index " + index_path.as_posix())
        return
    if page.status != "active":
        return
    if owner.status != "active":
        yield Problem(page.path, "WIKI007", "active page belongs to inactive module")
    section = None
    if owner.kind == "module":
        section = INDEX_SECTION.get(page.kind)
    if page.id not in {target.id for target in index_targets(owner, pages, root, section)}:
        yield Problem(page.path, "WIKI007", "active knowledge missing from owner index")


def inactive_index_errors(page, pages, root):
    sections = []
    if page.kind == "root" and page.path == Path("index.md"):
        sections.append(None)
    elif page.kind == "module" and page.status == "active":
        sections.extend(sorted(INDEX_SECTIONS))
    for section in sections:
        for target in index_targets(page, pages, root, section):
            if target.status != "active":
                yield Problem(page.path, "WIKI007", "inactive knowledge in current index: " + target.id)


def inspect_structure(pages, root):
    for page in pages.values():
        yield from section_errors(page)
        yield from acceptance_errors(page)
        yield from owner_errors(page, pages, root)
        yield from inactive_index_errors(page, pages, root)
