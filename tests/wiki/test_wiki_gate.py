import tempfile
import unittest
from pathlib import Path

from scripts.wiki.documents import parse_document
from scripts.checks.wiki import inspect_wiki
from scripts.wiki.index import KnowledgeIndex


class WikiGateTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.write("index.md", "# Index\n[MOD-ORDER 订单](modules/order/index.md)\n")
        self.write("overview.md", "# Overview\n")
        self.write("glossary.md", "# Glossary\n")
        self.write("modules/order/index.md", "---\nid: MOD-ORDER\ntype: module\ntitle: 订单\nstatus: active\nmodule: order\n---\n# 订单\n## 模块职责\n管理订单。\n## 业务边界\n不负责库存。\n## 功能索引\n- [FEAT-ORDER-001 创建订单](features/create.md)：创建订单。\n")
        self.write("modules/order/features/create.md", "---\nid: FEAT-ORDER-001\ntype: feature\ntitle: 创建订单\nstatus: active\nmodule: order\n---\n# 创建订单\n## 功能目标\n创建订单。\n## 触发条件\n用户提交。\n## 业务流程\n创建并返回结果。\n## 异常及边界场景\n拒绝无效请求。\n## 验收标准\n### AC-001 创建成功\nGiven：有效请求。\nWhen：提交。\nThen：返回订单。\n")

    def write(self, name, text):
        path = self.root / "docs/requirements" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def codes(self):
        return {issue.rule for issue in inspect_wiki(self.root)}

    def test_valid_module_and_feature(self):
        self.assertEqual(self.codes(), set())
        index = KnowledgeIndex.load(self.root)
        self.assertEqual(index.by_id["FEAT-ORDER-001"].metadata["module"], "order")

    def test_duplicate_id_and_bad_status(self):
        original = self.root / "docs/requirements/modules/order/features/create.md"
        self.write("modules/order/features/copy.md", original.read_text().replace("status: active", "status: unknown"))
        self.assertTrue({"WIKI003", "WIKI004"} <= self.codes())

    def test_duplicate_yaml_key(self):
        self.write("rules/bad.md", "---\nid: RULE-GLOBAL-001\nid: RULE-GLOBAL-002\n---\n# Bad\n")
        self.assertIn("WIKI002", self.codes())

    def test_invalid_reference_and_index(self):
        self.write("index.md", "# Index\n[MOD-WRONG 订单](modules/order/index.md)\n")
        self.assertIn("WIKI007", self.codes())

    def test_missing_required_heading(self):
        path = self.root / "docs/requirements/modules/order/features/create.md"
        path.write_text(path.read_text().replace("## 功能目标", "## 其他"))
        self.assertIn("WIKI005", self.codes())

    def test_examples_do_not_become_references(self):
        path = self.root / "docs/requirements/modules/order/features/create.md"
        path.write_text(path.read_text() + "\n```md\n[FEAT-MISSING-001](missing.md)\n### AC-001 Example\n```\n")
        self.assertEqual(self.codes(), set())
