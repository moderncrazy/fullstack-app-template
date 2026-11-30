import json
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PYTHON = ROOT / "backend/.venv/bin/python"
RULE = "RULE-ORDER-001"
FEATURE = "FEAT-ORDER-001"
OTHER = "FEAT-ORDER-002"
FLOW = "FLOW-GLOBAL-001"
MODULE = "MOD-ORDER"
HISTORICAL = "FEAT-ORDER-003"
ISOLATED = "RULE-GLOBAL-002"


class WikiImpactTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.wiki = self.root / "docs/requirements"
        self.write("index.md", "# Wiki\n[MOD-ORDER 订单](modules/order/index.md)\n")
        self.write("overview.md", "# 概述\n")
        self.write("glossary.md", "# 术语\n")
        self.page("modules/order/index.md", MODULE, "module", "order",
                  "## 功能索引\n[FEAT-ORDER-001 取消](features/cancel.md)\n[FEAT-ORDER-002 退款](features/refund.md)\n"
                  "## 业务规则索引\n[RULE-ORDER-001 规则](rules/status.md)\n")
        self.page("modules/order/rules/status.md", RULE, "rule", "order", "规则")
        self.page("modules/order/features/cancel.md", FEATURE, "feature", "order", "依赖 RULE-ORDER-001")
        self.page("modules/order/features/refund.md", OTHER, "feature", "order", "依赖 RULE-ORDER-001")
        self.page("flows/refund.md", FLOW, "flow", None, "依赖 FEAT-ORDER-001#AC-001 和 FEAT-ORDER-002")
        self.page("modules/order/features/history.md", HISTORICAL, "feature", "order", "依赖 RULE-ORDER-001", "deprecated")
        self.page("rules/isolated.md", ISOLATED, "rule", None, "没有引用")

    def write(self, name, content):
        path = self.wiki / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def page(self, name, identifier, kind, module, body, status="active"):
        front = f"---\nid: {identifier}\ntype: {kind}\ntitle: {identifier}\nstatus: {status}\n"
        if module:
            front += f"module: {module}\n"
        self.write(name, front + "---\n# 知识\n\n" + body + "\n")

    def command(self, *args):
        return subprocess.run([str(PYTHON), "-m", "scripts.wiki.cli", "--root", str(self.root),
                               "impact", *args], cwd=ROOT, capture_output=True, text=True)

    def query(self, *args):
        result = self.command(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def ids(self, result, key):
        return [item["id"] for item in result[key]]

    def test_reverse_diamond_dedup_and_navigation(self):
        result = self.query(RULE)
        self.assertEqual(self.ids(result, "direct_dependents"), [FEATURE, OTHER])
        self.assertEqual(self.ids(result, "indirect_dependents"), [FLOW])
        self.assertEqual(result["indirect_dependents"][0]["distance"], 2)
        self.assertEqual(result["indirect_dependents"][0]["via"], [RULE, FEATURE, FLOW])
        self.assertEqual(self.ids(result, "navigation_indexes"), [MODULE])
        self.assertEqual(result["direct_references"], [])
        self.assertNotIn("body", result["indirect_dependents"][0])

    def test_forward_and_indirect(self):
        result = self.query(FLOW)
        self.assertEqual(self.ids(result, "direct_references"), [FEATURE, OTHER])
        self.assertEqual(self.ids(result, "indirect_references"), [RULE])
        self.assertEqual(result["indirect_references"][0]["via"], [FLOW, FEATURE, RULE])

    def test_cycle_excludes_self(self):
        self.page("modules/order/rules/status.md", RULE, "rule", "order", "依赖 FLOW-GLOBAL-001")
        result = self.query(RULE)
        self.assertEqual(self.ids(result, "direct_references"), [FLOW])
        self.assertEqual(self.ids(result, "indirect_references"), [FEATURE, OTHER])
        self.assertEqual(self.ids(result, "direct_dependents"), [FEATURE, OTHER])
        self.assertEqual(self.ids(result, "indirect_dependents"), [FLOW])

    def test_status_filter(self):
        self.assertNotIn(HISTORICAL, self.ids(self.query(RULE), "direct_dependents"))
        self.assertIn(HISTORICAL, self.ids(self.query(RULE, "--status", "all"), "direct_dependents"))
        self.assertEqual(self.ids(self.query(HISTORICAL), "direct_references"), [RULE])

    def test_isolated_and_unknown(self):
        result = self.query(ISOLATED)
        for key in ("direct_references", "indirect_references", "direct_dependents", "indirect_dependents"):
            self.assertEqual(result[key], [])
        unknown = self.command("RULE-MISSING-999")
        self.assertNotEqual(unknown.returncode, 0)
        self.assertIn("unknown knowledge ID", unknown.stderr)
