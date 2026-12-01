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

    def test_missing_and_inactive_index(self):
        self.write("index.md", "# Index\n")
        self.assertIn("WIKI008", self.codes())
        path = self.root / "docs/requirements/modules/order/features/create.md"
        path.write_text(path.read_text().replace("status: active", "status: deprecated"))
        self.assertIn("WIKI009", self.codes())

    def test_invalid_path_and_broken_link(self):
        self.write("misplaced.md", "# Wrong\n")
        self.write("overview.md", "# Overview\n[Missing](missing.md)\n")
        self.assertTrue({"WIKI001", "WIKI006"} <= self.codes())

    def test_active_rule_reference_and_ac_validation(self):
        path = self.root / "docs/requirements/modules/order/features/create.md"
        original = path.read_text()
        self.write("modules/order/features/create.md", original + "\n[FEAT-ORDER-001#AC-099](create.md)\n")
        self.assertIn("WIKI011", self.codes())
        self.write("modules/order/features/create.md", original + "\n### AC-001 Duplicate\n")
        self.assertIn("WIKI011", self.codes())

    def test_missing_module_mapping(self):
        path = self.root / "backend/app/features/inventory/services/stock.py"
        path.parent.mkdir(parents=True)
        path.write_text("def stock() -> None: pass\n")
        self.assertIn("WIKI012", self.codes())
        self.write("module-map.yaml", "backend:\n  inventory: MOD-ORDER\n")
        self.assertEqual(self.codes(), set())

    def test_contract_references(self):
        path = self.root / "docs/requirements/modules/order/features/create.md"
        original = path.read_text()
        design = self.root / "docs/design"
        (design / "api").mkdir(parents=True)
        (design / "database").mkdir()
        (design / "api/openapi.yaml").write_text("paths:\n  /orders:\n    post:\n      operationId: create_order\n")
        (design / "database/schema.sql").write_text("CREATE TABLE orders (id bigint PRIMARY KEY);")
        path.write_text(original + "\noperationId:create_order table:orders field:orders.id\n")
        self.assertEqual(self.codes(), set())
        path.write_text(original + "\noperationId:missing table:missing field:orders.unknown\n")
        self.assertTrue({"WIKI013", "WIKI014"} <= self.codes())

    def test_declared_requirement_reference(self):
        path = self.root / "backend/app/features/order/domain/rules.py"
        path.parent.mkdir(parents=True)
        path.write_text('def rule() -> None:\n    """@logic business rule\n      requirement FEAT-ORDER-001\n    """\n')
        self.assertEqual(self.codes(), set())
        path.write_text(path.read_text().replace("FEAT-ORDER-001", "FEAT-ORDER-099"))
        self.assertIn("WIKI015", self.codes())

    def test_active_reference_to_deprecated_knowledge(self):
        self.write("modules/order/features/old.md", self.root.joinpath("docs/requirements/modules/order/features/create.md").read_text().replace("FEAT-ORDER-001", "FEAT-ORDER-002").replace("status: active", "status: deprecated"))
        path = self.root / "docs/requirements/modules/order/features/create.md"
        path.write_text(path.read_text() + "\n[FEAT-ORDER-002 Old](old.md)\n")
        self.assertIn("WIKI010", self.codes())

    def test_changed_spec_reference(self):
        from scripts.wiki.specs import spec_issues
        path = "development/tasks/new/spec.md"
        spec = self.root / path
        spec.parent.mkdir(parents=True)
        spec.write_text("# Spec\nFEAT-ORDER-001#AC-001\n")
        index = KnowledgeIndex.load(self.root)
        self.assertEqual(list(spec_issues(index, [path])), [])
        spec.write_text("# Spec\nFEAT-ORDER-001#AC-009\n")
        self.assertEqual({issue.rule for issue in spec_issues(index, [path])}, {"WIKI016"})
        self.assertEqual(list(spec_issues(index, [])), [])

    def write_test(self, name, source):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source, encoding="utf-8")
        return path

    def test_declared_python_ac_references_are_validated(self):
        source = 'def test_behavior():\n    """@ac FEAT-ORDER-001#AC-001"""\n    verify()\n'
        path = self.write_test("backend/tests/unit/test_order.py", source)
        self.assertEqual(self.codes(), set())
        for marker, rule in (
            ("FEAT-ORDER-001", "TEST004"),
            ("FEAT-ORDER-001#AC-01", "TEST004"),
            ("FEAT-ORDER-001#AC-099", "TEST005"),
            ("FEAT-UNKNOWN-001#AC-001", "TEST005"),
        ):
            with self.subTest(marker=marker):
                path.write_text(source.replace("FEAT-ORDER-001#AC-001", marker))
                self.assertIn(rule, self.codes())

    def test_declared_typescript_ac_references_are_validated(self):
        source = "import { test as check } from 'vitest'\n/** @ac FEAT-ORDER-001#AC-001 */\ncheck('behavior', () => verify())\n"
        path = self.write_test("frontend/tests/unit/order.test.ts", source)
        self.assertEqual(self.codes(), set())
        path.write_text(source.replace("#AC-001", "#AC-099"))
        self.assertIn("TEST005", self.codes())
        path.write_text(source.replace("#AC-001", "#bad"))
        self.assertIn("TEST004", self.codes())

    def test_ac_removal_and_deprecation_invalidate_current_tests(self):
        self.write_test("backend/tests/unit/test_order.py",
                        'def test_behavior():\n    """@ac FEAT-ORDER-001#AC-001"""\n    verify()\n')
        path = self.root / "docs/requirements/modules/order/features/create.md"
        original = path.read_text()
        path.write_text(original.replace("### AC-001", "### AC-002"))
        self.assertIn("TEST005", self.codes())
        path.write_text(original.replace("status: active", "status: deprecated"))
        self.assertIn("TEST005", self.codes())

    def test_ac_backlinks_use_declarations_not_example_strings(self):
        from scripts.wiki.query import parser, query
        path = "backend/tests/unit/test_order.py"
        self.write_test(path, 'def test_behavior():\n    """@ac FEAT-ORDER-001#AC-001"""\n'
                        '    verify("example @ac FEAT-MISSING-001#AC-009")\n')
        self.write_test("frontend/tests/unit/example.test.ts",
                        "import { test } from 'vitest'\ntest('example', () => verify('@ac FEAT-MISSING-001#AC-009'))")
        self.assertEqual(self.codes(), set())
        index = KnowledgeIndex.load(self.root)
        args = parser().parse_args(["backlinks", "FEAT-ORDER-001#AC-001"])
        results = query(index, args)
        self.assertEqual([(item["path"], item["target"]) for item in results],
                         [(path, "FEAT-ORDER-001#AC-001")])
