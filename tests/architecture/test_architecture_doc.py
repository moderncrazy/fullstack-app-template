import tempfile
import unittest
from pathlib import Path

from scripts.checks.architecture_doc_check import inspect
from scripts.checks.architecture_markdown import ENTRY, missing_reference_change

GRAPH = "\x60\x60\x60mermaid\nflowchart TB\n A --> B\n\x60\x60\x60"
SEQUENCE = "\x60\x60\x60mermaid\nsequenceDiagram\n A->>B: Request\n\x60\x60\x60"
INSTANCE = "| 资源 ID | 资源类型 | 产品及版本 | 环境 | 规格要求 | 用途 |"
LOGICAL = "| 所属资源 ID | 逻辑资源类型 | 资源名称 | 环境 | 使用方 | 权限要求 | 用途 |"
ROW = "| RES-PG | 数据库 | PG 17 | Test、Production | 20GB | 数据 |"
LOGICAL_ROW = "| RES-PG | Database | app | Test | Backend | DML | 数据 |"
APP = "| Backend | API | 业务 | 容器 | PG | backend/ |"


def sample():
    return "\n".join((
        "# 架构", "## 系统边界", "本系统。", "## 业务架构", "无预设业务能力。",
        "## 技术架构", GRAPH, "## 技术栈", "Python", "## 应用及服务设计",
        "| 应用/服务名称 | 类型 | 核心职责 | 部署方式 | 依赖 | 代码路径 |",
        "|---|---|---|---|---|---|", APP, "## 系统拓扑", GRAPH,
        "## 基础设施及中间件资源清单", "### 实例级资源", INSTANCE,
        "|---|---|---|---|---|---|", ROW, "### 逻辑级资源", LOGICAL,
        "|---|---|---|---|---|---|---|", LOGICAL_ROW, "## 核心技术流程",
        "### 请求", SEQUENCE, "",
    ))


class ArchitectureDocTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.entry = self.root / ENTRY
        self.entry.parent.mkdir(parents=True)
        (self.root / "backend").mkdir()

    def check(self, content):
        self.entry.write_text(content, encoding="utf-8")
        return inspect(self.root)

    def assert_rule(self, content, rule):
        self.assertTrue(any(rule in error for error in self.check(content)), rule)

    def test_missing_entry(self):
        self.assertIn("ARCHDOC-001", inspect(self.root)[0])

    def test_valid_and_minimal(self):
        self.assertEqual(self.check(sample()), [])
        minimal = sample().split("### 实例级资源")[0] + "无相关资源。\n"
        self.assertEqual(self.check(minimal), [])
        self.assertEqual(self.check(sample() + "## 自定义章节\n内容\n"), [])

    def test_required_sections(self):
        self.assert_rule(sample().replace("## 系统边界", "## 非标准"), "ARCHDOC-002")
        self.assert_rule(sample() + "## 系统边界\n重复", "ARCHDOC-002")

    def test_diagrams(self):
        self.assert_rule(sample().replace(GRAPH, "", 1), "ARCHDOC-003")
        self.assert_rule(sample().replace(GRAPH, SEQUENCE, 1), "ARCHDOC-004")
        self.assert_rule(sample().replace(SEQUENCE, GRAPH), "ARCHDOC-005")
        self.assert_rule(sample() + "### 无图流程\n内容\n", "ARCHDOC-005")

    def test_resource_structure(self):
        self.assert_rule(sample().replace(INSTANCE, INSTANCE.replace("规格要求", "容量")), "ARCHDOC-006")
        self.assert_rule(sample().replace(ROW, ROW.replace("20GB", "")), "ARCHDOC-007")
        self.assert_rule(sample().replace(ROW, ROW + "\n" + ROW.replace("Test、Production", "Test")), "ARCHDOC-008")
        self.assert_rule(sample().replace(LOGICAL_ROW, LOGICAL_ROW.replace("RES-PG", "RES-UNKNOWN")), "ARCHDOC-009")
        self.assert_rule(sample().replace(LOGICAL_ROW, LOGICAL_ROW.replace("Test", "UAT")), "ARCHDOC-010")

    def test_references(self):
        self.assert_rule(sample() + "\n[缺失](missing.md)\n", "ARCHDOC-011")
        self.assert_rule(sample().replace(APP, APP.replace("backend/", "missing/")), "ARCHDOC-012")
        self.assertTrue(missing_reference_change(self.root, ["missing/last.py"]))
        self.assertFalse(missing_reference_change(self.root, ["backend/app.py"]))

    def test_split_architecture_and_empty_logical_resources(self):
        (self.entry.parent / "technology.md").write_text("# 技术\n" + GRAPH, encoding="utf-8")
        content = sample().replace(GRAPH, "[技术](technology.md)", 1)
        self.assertEqual(self.check(content), [])
        content = sample().replace(LOGICAL + "\n|---|---|---|---|---|---|---|\n" + LOGICAL_ROW,
                                   "无相关资源。")
        self.assertEqual(self.check(content), [])


    def test_separate_sequence_fragments(self):
        for name in ("first", "second"):
            (self.entry.parent / (name + ".md")).write_text("# 请求\n" + SEQUENCE, encoding="utf-8")
        content = sample().replace("### 请求\n" + SEQUENCE,
                                   "### 第一项\n[时序](first.md)\n### 第二项\n[时序](second.md)")
        self.assertEqual(self.check(content), [])
        (self.entry.parent / "first.md").write_text("# 请求\n" + GRAPH, encoding="utf-8")
        self.assert_rule(content, "ARCHDOC-005")

    def test_empty_and_unclosed_diagram(self):
        empty = "\x60\x60\x60mermaid\n\x60\x60\x60"
        self.assert_rule(sample().replace(SEQUENCE, empty), "ARCHDOC-005")
        self.assert_rule(sample().replace(SEQUENCE, SEQUENCE[:-3]), "ARCHDOC-005")
        self.assert_rule(sample().replace(GRAPH, empty, 1), "ARCHDOC-004")
