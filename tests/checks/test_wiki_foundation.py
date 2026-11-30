import json
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PYTHON = ROOT / "backend/.venv/bin/python"
MODULE = "modules/order/index.md"
FEATURE = "modules/order/features/cancel.md"
RULE = "modules/order/rules/status.md"


class WikiFoundationTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.wiki = self.root / "docs/requirements"
        self.write("index.md", "# Wiki\n\n[MOD-ORDER 订单](modules/order/index.md) — 订单能力\n")
        self.write("overview.md", "# 概述\n")
        self.write("glossary.md", "# 术语\n")
        self.write(MODULE, "---\nid: MOD-ORDER\ntype: module\ntitle: 订单\nstatus: active\nmodule: order\n---\n# 订单\n\n## 模块职责\n订单生命周期\n## 业务边界\n负责订单，不负责支付\n## 功能索引\n[FEAT-ORDER-001 取消订单](features/cancel.md) — 取消能力\n## 业务规则索引\n[RULE-ORDER-001 状态规则](rules/status.md) — 订单状态约束\n")
        self.write(FEATURE, "---\nid: FEAT-ORDER-001\ntype: feature\ntitle: 取消订单\nstatus: active\nmodule: order\n---\n# 取消订单\n## 功能目标\n取消未发货订单。\n## 触发条件\n用户申请取消。\n## 业务流程\n依据 [RULE-ORDER-001 状态规则](../rules/status.md)。\n## 异常及边界场景\n已发货时拒绝。\n## 验收标准\n### AC-001 已发货拒绝\nGiven 已发货；When 取消；Then 拒绝。\n")
        self.write(RULE, "---\nid: RULE-ORDER-001\ntype: rule\ntitle: 状态规则\nstatus: active\nmodule: order\n---\n# 状态规则\n## 规则目标\n限制取消状态。\n## 适用范围\n订单。\n## 触发条件\n取消申请。\n## 规则定义\n未发货可取消。\n## 业务约束\n已发货禁止取消。\n## 结果及例外\n返回规则结果。\n")

    def write(self, name, text):
        target = self.wiki / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def change(self, name, old, new):
        path = self.wiki / name
        self.write(name, path.read_text(encoding="utf-8").replace(old, new))

    def command(self, module, *args):
        return subprocess.run(
            [str(PYTHON), "-m", module, "--root", str(self.root), *args],
            cwd=ROOT, capture_output=True, text=True,
        )

    def check(self):
        return self.command("scripts.checks.wiki")

    def assert_rule(self, rule):
        result = self.check()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(rule, result.stderr)

    def query(self, *args):
        result = self.command("scripts.wiki.cli", *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_valid_wiki(self):
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_missing_front_matter(self):
        self.write(FEATURE, "# 取消订单\n")
        self.assert_rule("WIKI002")

    def test_wrong_module(self):
        self.change(FEATURE, "module: order", "module: other")
        self.assert_rule("WIKI003")

    def test_duplicate_id(self):
        self.write("modules/order/features/copy.md", (self.wiki / FEATURE).read_text())
        self.assert_rule("WIKI004")

    def test_missing_required_section(self):
        self.change(FEATURE, "## 功能目标", "## 其他")
        self.assert_rule("WIKI005")

    def test_duplicate_acceptance_id(self):
        self.change(FEATURE, "Then 拒绝。", "Then 拒绝。\n### AC-001 重复\n拒绝。")
        self.assert_rule("WIKI006")

    def test_missing_index(self):
        self.change(MODULE, "[FEAT-ORDER-001 取消订单](features/cancel.md)", "暂无")
        self.assert_rule("WIKI007")

    def test_wrong_link_id(self):
        self.change(FEATURE, "RULE-ORDER-001 状态规则", "RULE-ORDER-009 状态规则")
        self.assert_rule("WIKI008")

    def test_wrong_acceptance_reference(self):
        self.change(FEATURE, "已发货时拒绝。", "参见 FEAT-ORDER-001#AC-999。")
        self.assert_rule("WIKI009")

    def test_queries_return_summary_and_target_body(self):
        found = self.query("search", "取消")
        self.assertTrue(any(item["id"] == "FEAT-ORDER-001" for item in found))
        self.assertTrue(all("body" not in item for item in found))
        page = self.query("get", "FEAT-ORDER-001")
        self.assertIn("### AC-001", page["body"])
        self.assertIn("RULE-ORDER-001", [item["id"] for item in self.query("references", "FEAT-ORDER-001")])
        self.assertIn("FEAT-ORDER-001", [item["id"] for item in self.query("backlinks", "RULE-ORDER-001")])


    def test_missing_root_page(self):
        (self.wiki / "glossary.md").unlink()
        self.assert_rule("WIKI001")

    def test_duplicate_metadata_key(self):
        self.change(FEATURE, "status: active", "status: active\nstatus: draft")
        self.assert_rule("WIKI002")

    def test_wrong_type(self):
        self.change(FEATURE, "type: feature", "type: rule")
        self.assert_rule("WIKI003")

    def test_inactive_page_cannot_appear_in_active_index(self):
        self.change(FEATURE, "status: active", "status: draft")
        self.assert_rule("WIKI007")
        self.assertFalse(any(item["id"] == "FEAT-ORDER-001" for item in self.query("search", "取消")))
        self.assertTrue(any(item["id"] == "FEAT-ORDER-001" for item in self.query("search", "取消", "--status", "draft")))

    def test_code_fence_is_not_a_reference_but_is_section_content(self):
        diagram = "\x60\x60\x60mermaid\ngraph TD\n  A --> B\n  %% FEAT-MISSING-999\n\x60\x60\x60"
        self.change(FEATURE, "依据 [RULE-ORDER-001 状态规则](../rules/status.md)。", diagram)
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_module_backlinks_include_root_navigation(self):
        result = self.query("backlinks", "MOD-ORDER")
        self.assertTrue(any(item["path"] == "docs/requirements/index.md" for item in result))
