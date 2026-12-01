"""Regression cases migrated from the superseded Wiki foundation and impact PR."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.checks.wiki import inspect_wiki
from scripts.wiki.index import KnowledgeIndex
from scripts.wiki.impact import traverse
from scripts.wiki.references import Reference, wiki_relationships
from scripts.wiki.query import parser, query

ROOT = Path(__file__).resolve().parents[2]
RULE = "RULE-ORDER-001"
FEATURE = "FEAT-ORDER-001"
OTHER = "FEAT-ORDER-002"
FLOW = "FLOW-GLOBAL-001"
MODULE = "MOD-ORDER"


class ConsolidationTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.wiki = self.root / "docs/requirements"
        self.write("index.md", "# Wiki\n[MOD-ORDER 订单](modules/order/index.md)\n")
        self.write("overview.md", "# Overview\n")
        self.write("glossary.md", "# Glossary\n")
        self.module = self.write("modules/order/index.md", "---\nid: MOD-ORDER\ntype: module\ntitle: 订单\nstatus: active\nmodule: order\n---\n# 订单\n## 模块职责\n管理订单。\n## 业务边界\n不负责库存。\n## 功能索引\n[FEAT-ORDER-001 创建](features/create.md)：创建订单。\n")
        self.feature = self.write("modules/order/features/create.md", "---\nid: FEAT-ORDER-001\ntype: feature\ntitle: 创建\nstatus: active\nmodule: order\n---\n# 创建\n## 功能目标\n创建订单。\n## 触发条件\n提交。\n## 业务流程\n创建。\n## 异常及边界场景\n拒绝无效订单。\n## 验收标准\n### AC-001 创建成功\nGiven：有效请求。\nWhen：提交。\nThen：返回订单。\n")

    def write(self, name, content):
        path = self.wiki / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def change(self, path, old, new):
        path.write_text(path.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")

    def codes(self):
        return {issue.rule for issue in inspect_wiki(self.root)}

    def test_required_section_empty_and_duplicate(self):
        self.change(self.feature, "创建订单。\n## 触发条件", "\n## 触发条件")
        self.assertIn("WIKI005", self.codes())
        self.change(self.feature, "## 功能目标\n", "## 功能目标\n目标。\n## 功能目标\n重复。\n")
        self.assertIn("WIKI005", self.codes())

    def test_code_fence_counts_as_section_content_not_reference(self):
        fence = "\x60\x60\x60"
        diagram = fence + "mermaid\ngraph TD\n A --> B\n %% FEAT-MISSING-999\n" + fence
        self.change(self.feature, "## 业务流程\n创建。", "## 业务流程\n" + diagram)
        self.assertEqual(self.codes(), set())

    def test_acceptance_must_be_in_acceptance_section(self):
        self.change(self.feature, "## 验收标准\n### AC-001 创建成功", "### AC-001 创建成功")
        self.feature.write_text(self.feature.read_text() + "\n## 验收标准\n暂无。\n")
        self.assertIn("WIKI011", self.codes())

    def test_index_membership_must_be_in_correct_section(self):
        self.change(self.module, "## 功能索引\n[FEAT-ORDER-001 创建](features/create.md)：创建订单。", "## 功能索引\n暂无。\n## 关联模块\n[FEAT-ORDER-001 创建](features/create.md)：创建订单。")
        self.assertIn("WIKI008", self.codes())

    def test_missing_root_and_module_owner(self):
        (self.wiki / "glossary.md").unlink()
        self.module.unlink()
        self.change(self.feature, "status: active", "status: draft")
        self.assertTrue({"WIKI001", "WIKI004"} <= self.codes())

    def test_self_acceptance_reference_is_validated(self):
        self.feature.write_text(self.feature.read_text() + "\n参见 FEAT-ORDER-001#AC-999。\n")
        self.assertIn("WIKI011", self.codes())

    def test_duplicate_id_query_fails_instead_of_picking_arbitrary_page(self):
        self.write("modules/order/features/copy.md", self.feature.read_text())
        command = [str(ROOT / "backend/.venv/bin/python"), "-m", "scripts.wiki.query",
                   "--root", str(self.root), "get", FEATURE, "--json"]
        result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("WIKI003", result.stderr)

    def test_diamond_paths_and_navigation_do_not_propagate(self):
        edges = [
            Reference(FEATURE, RULE, "wiki_link", "create.md", 2),
            Reference(OTHER, RULE, "wiki_link", "refund.md", 2),
            Reference(FLOW, FEATURE, "wiki_link", "flow.md", 2),
            Reference(FLOW, OTHER, "wiki_link", "flow.md", 3),
            Reference(MODULE, RULE, "index_entry", "index.md", 4),
            Reference(MODULE, "FEAT-ORDER-999", "index_entry", "index.md", 5),
        ]
        result = traverse(edges, RULE)
        by_target = {item["target"]: item for item in result}
        self.assertEqual(set(by_target), {FEATURE, OTHER, FLOW, MODULE})
        self.assertEqual(len(by_target[FLOW]["path"]), 2)
        self.assertEqual(by_target[FLOW]["path"][0]["source"], FEATURE)
        self.assertEqual(by_target[FLOW]["path"][0]["direction"], "reverse")
        self.assertEqual(len(result), len(by_target))

    def test_index_navigation_is_terminal_even_from_module(self):
        edges = [
            Reference(MODULE, FEATURE, "index_entry", "index.md", 2),
            Reference(FEATURE, RULE, "wiki_link", "feature.md", 3),
        ]
        self.assertEqual({item["target"] for item in traverse(edges, MODULE)}, {FEATURE})

    def test_draft_and_deprecated_are_not_used_as_hidden_bridges(self):
        history = self.write("modules/order/features/history.md", self.feature.read_text().replace(FEATURE, OTHER).replace("status: active", "status: deprecated"))
        self.feature.write_text(self.feature.read_text() + "\n[" + OTHER + " 历史](history.md)\n")
        history.write_text(history.read_text() + "\n[FLOW-GLOBAL-001 流程](../../../flows/refund.md)\n")
        self.write("flows/refund.md", "---\nid: FLOW-GLOBAL-001\ntype: flow\ntitle: 流程\nstatus: active\n---\n# 流程\n")
        index = KnowledgeIndex.load(self.root)
        active = query(index, parser().parse_args(["impact", FEATURE, "--json"]))
        all_states = query(index, parser().parse_args(["impact", FEATURE, "--status", "all", "--json"]))
        self.assertNotIn(FLOW, {item["target"] for item in active["impacts"]})
        self.assertIn(FLOW, {item["target"] for item in all_states["impacts"]})
