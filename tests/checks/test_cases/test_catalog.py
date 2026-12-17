from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts.checks.run import selected
from scripts.checks.test_cases import gaps, warning
from scripts.test_cases.catalog import SAMPLES, coverage, scope
from scripts.test_cases.delivery import historical, policy, retired_ids
from scripts.test_cases.query import arguments, query
from scripts.test_cases.validation import validate
from scripts.wiki.index import KnowledgeIndex


ROOT = Path(__file__).resolve().parents[3]
FEATURE = "FEAT-CATEGORY-001"
AC = FEATURE + "#AC-003"


class Cases(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copytree(ROOT / SAMPLES, self.root / SAMPLES)
        self.row = json.loads((self.root / SAMPLES / "example.jsonl").read_text())
        self.page = self.root / "docs/requirements/modules/category/features/create.md"
        self.file = self.root / "docs/testing/modules/category/features/create.jsonl"
        self.file.parent.mkdir(parents=True)
        self.page.parent.mkdir(parents=True)
        self.page.write_text("---\nid: " + FEATURE + "\ntitle: 新增\ntype: feature\nstatus: active\n"
                             "module: category\n---\n## 验收标准\n### AC-003 取消\n")
        self.write()
        self.git("init", "-q")
        self.git("config", "user.name", "Cases")
        self.git("config", "user.email", "cases@example.invalid")
        self.commit()

    def write(self):
        self.file.write_text(json.dumps(self.row) + "\n")

    def git(self, *args):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        return subprocess.check_output(["git", *args], cwd=self.root, text=True, env=env).strip()

    def commit(self):
        self.git("add", ".")
        self.git("commit", "-qm", "fixture")
        return self.git("rev-parse", "HEAD")

    def validate(self):
        self.index = KnowledgeIndex.load(self.root)
        self.issues = []
        self.records = list(validate(self.index, set(), self.issues))
        return {item.rule for item in self.issues}

    def test_positive_and_negative_schema(self):
        self.assertEqual(set(), self.validate())
        self.row["author"] = "extra"
        self.write()
        self.assertIn("CASE005", self.validate())
        self.file.write_text('{"id":1,"id":2}\n\n')
        self.assertIn("CASE002", self.validate())

    def test_steps_and_variables(self):
        self.row["steps"][0].update(order=2, execution="{{$.missing}} {{bad}}")
        self.row["variables"]["unused"] = 4
        self.write()
        self.assertEqual({"CASE022", "CASE027", "CASE028", "CASE029"}, self.validate())
        self.row["steps"][1]["expected"] = {}
        self.write()
        self.assertIn("CASE025", self.validate())

    def test_references_and_stage(self):
        self.page.unlink()
        self.assertEqual({"CASE014", "CASE017", "CASE019"}, self.validate())
        for item in self.issues:
            self.assertTrue(warning(item, "hook", set()))
            self.assertFalse(warning(item, "hook", {item.path}))
            self.assertFalse(warning(item, "pr", set()))

    def test_history(self):
        base = self.git("rev-parse", "HEAD")
        self.file.unlink()
        removed = self.commit()
        self.assertIn(self.row["id"], historical(self.root, removed))
        self.assertIn(self.row["id"], retired_ids(self.root, removed))
        self.write()
        self.commit()
        self.assertIn(self.row["id"], retired_ids(self.root, base))

    def test_delivery_and_stages(self):
        self.page.with_name("other.md").write_text(self.page.read_text().replace("001", "002"))
        self.commit()
        base = self.git("rev-parse", "HEAD")
        self.file.unlink()
        self.commit()
        self.validate()
        with patch.dict(os.environ, {}, clear=True):
            issues = list(gaps(self.index, self.records, base))
        self.assertEqual(["CASE030", "CASE031"], [item.rule for item in issues])
        for item in issues:
            self.assertTrue(warning(item, "push", set()))
            self.assertFalse(warning(item, "pr", set()))
        for env in ({"GITHUB_EVENT_NAME": "pull_request", "WIKI_BASE": base},
                    {"CI_MERGE_REQUEST_IID": "7", "CI_MERGE_REQUEST_DIFF_BASE_SHA": base}):
            self.assertEqual(("pr", base), policy(self.root, env))

    def test_indirect_coverage_and_duplicate(self):
        rule = self.page.parent.parent / "rules/limit.md"
        rule.parent.mkdir()
        rule.write_text("---\nid: RULE-CATEGORY-001\ntitle: 限制\ntype: rule\nstatus: active\n---\n")
        self.page.write_text(self.page.read_text() + "[RULE-CATEGORY-001](../rules/limit.md)\n")
        self.file.write_text(self.file.read_text() * 2)
        self.assertIn("CASE011", self.validate())
        names = scope(self.index, {"RULE-CATEGORY-001"})
        self.assertIn(FEATURE, names)
        self.assertEqual(100, coverage(self.index, [self.row], names)["ac"]["percent"])

    def cli(self, *argv):
        with patch("sys.argv", ["query.py", *argv, "--json"]):
            return query(self.index, self.records, arguments())

    def test_commands(self):
        self.validate()
        case = self.row["id"]
        self.assertEqual(self.row, self.cli("get", case))
        self.assertIn(AC, self.cli("references", case)["references"])
        self.assertEqual(1, self.cli("search", "取消")["total"])
        self.assertEqual(1, self.cli("list", "--module", "category")["total"])
        self.assertEqual(1, self.cli("impact", FEATURE)["total"])
        self.assertEqual(1, self.cli("backlinks", AC)["total"])
        self.assertEqual(1, self.cli("stats")["total"])
        self.assertEqual([], self.cli("coverage", "--uncovered")["ac"])
        self.assertEqual(["TC-CATEGORY-002"], self.cli("next-id", "--module", "category"))

    def test_hook_tasks(self):
        self.assertEqual({"test-cases"}, selected(["docs/testing/flows/pay.jsonl"]))
        self.assertEqual({"test-cases", "python-rules", "case-regression"},
                         selected(["tests/checks/test_cases/test_catalog.py"]))
        self.assertIn("test-cases", selected(["docs/requirements/index.md"]))
        self.assertNotIn("test-cases", selected(["backend/app/main.py"]))

    def test_real_push_and_pr_entry(self):
        from scripts.checks.test_cases import check
        base = self.git("rev-parse", "HEAD")
        self.page.write_text(self.page.read_text() + "### AC-004 保存\n")
        self.commit()
        for stage, code in (("push", 0), ("pull_request", 1)):
            with patch.dict(os.environ, {"GITHUB_EVENT_NAME": stage, "WIKI_BASE": base}, clear=True):
                output = StringIO()
                with redirect_stdout(output):
                    self.assertEqual(code, check(self.root))
                self.assertIn("CASE030", output.getvalue())
        self.row["acceptanceCriteria"].append(FEATURE + "#AC-004")
        self.write()
        self.commit()
        with patch.dict(os.environ, {"GITHUB_EVENT_NAME": "pull_request", "WIKI_BASE": base}, clear=True):
            self.assertEqual(0, check(self.root))

    def test_flow_owner_and_ac(self):
        flow = self.root / "docs/requirements/flows/order.md"
        flow.parent.mkdir()
        flow.write_text("---\nid: FLOW-GLOBAL-001\ntitle: 履约\ntype: flow\nstatus: active\n"
                        "---\n## 验收标准\n### AC-001 协作\n")
        target = self.root / "docs/testing/flows/order.jsonl"
        target.parent.mkdir()
        self.row.update(id="TC-GLOBAL-001", acceptanceCriteria=["FLOW-GLOBAL-001#AC-001"])
        target.write_text(json.dumps(self.row))
        self.assertEqual({"CASE018", "CASE020"}, self.validate())
        self.row["flows"] = ["FLOW-GLOBAL-001"]
        target.write_text(json.dumps(self.row))
        self.assertEqual(set(), self.validate())
        self.assertEqual(1, self.cli("coverage", "--module", "global")["flow"]["covered"])

    def test_staged_case_reference_blocks_but_wiki_only_warns(self):
        from scripts.checks.test_cases import check
        self.page.unlink()
        env = {"WIKI_GIT_ROOT": str(self.root), "WIKI_BASE": self.git("rev-parse", "HEAD")}
        for path, expected in ((self.page, 0), (self.file, 1)):
            env["CASE_STAGED"] = str(path.relative_to(self.root))
            with patch.dict(os.environ, env, clear=True), redirect_stdout(StringIO()):
                self.assertEqual(expected, check(self.root))
