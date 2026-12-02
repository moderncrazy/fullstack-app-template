import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class GitHooksIntegration(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.repo = Path(scratch.name)
        for folder in (".githooks", "scripts/checks", "scripts/ci", "scripts/wiki", "scripts/database", "docs/requirements", "backend/config"):
            shutil.copytree(ROOT / folder, self.repo / folder, ignore=shutil.ignore_patterns("__pycache__"))
        for name in ("pyproject.toml", "uv.lock", ".python-version"):
            shutil.copyfile(ROOT / "backend" / name, self.repo / "backend" / name)
        (self.repo / "backend/.venv").symlink_to((ROOT / "backend/.venv").resolve(), target_is_directory=True)
        (self.repo / "frontend").mkdir()
        for name in ("package.json", "package-lock.json"):
            shutil.copyfile(ROOT / "frontend" / name, self.repo / "frontend" / name)
        (self.repo / "frontend/node_modules").symlink_to((ROOT / "frontend/node_modules").resolve(), target_is_directory=True)
        shutil.copyfile(ROOT / ".gitignore", self.repo / ".gitignore")
        (self.repo / "docs/requirements/module-map.yaml").unlink()
        (self.repo / "docs/requirements/index.md").write_text("# Requirements Wiki\n[Overview](overview.md)\n[Glossary](glossary.md)\n")
        # No frontend runtime in this fixture; the code-index entry is irrelevant.
        (self.repo / "scripts/checks/ts_chain_index.mjs").unlink()
        self.git("init", "-q")
        self.git("config", "user.name", "Scaffold Verification")
        self.git("config", "user.email", "verification@example.invalid")
        self.git("add", ".")
        self.git("commit", "-qm", "chore: prepare hook fixture")
        self.git("config", "core.hooksPath", ".githooks")
        self.spec = self.repo / "development/tasks/fixture/spec.md"
        self.spec.parent.mkdir(parents=True)
        self.valid_spec = "# 示例\n## 问题\n测试\n## 实现决策\n测试\n## 测试决策\n测试\n## 范围外\n测试\n## 验收标准\n测试\n"

    def git(self, *args, check=True):
        return subprocess.run(
            ["git", *args], cwd=self.repo, text=True, capture_output=True, check=check,
            env={key: value for key, value in os.environ.items() if not key.startswith("GIT_")},
        )

    def test_doc_commit_checks_staged_content_only(self):
        self.spec.write_text(self.valid_spec)
        self.git("add", ".")
        self.spec.write_text("unstaged invalid text")
        result = self.git("commit", "-m", "docs: add fixture specification")
        self.assertIn("[checks] docs", result.stderr)
        self.assertNotIn("[checks] python-rules", result.stderr)
        self.assertEqual(self.git("show", f"HEAD:{self.spec.relative_to(self.repo)}").stdout, self.valid_spec)

        self.git("add", ".")
        self.spec.write_text(self.valid_spec)
        result = self.git("commit", "-m", "docs: reject staged invalid text", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DOC001", result.stderr)

    def test_message_and_pre_push(self):
        self.spec.write_text(self.valid_spec)
        self.git("add", ".")
        result = self.git("commit", "-m", "bad message", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("GIT001", result.stderr)
        self.assertFalse((self.repo / ".githooks/pre-push").exists())

    def test_delete_referenced_document_is_rejected(self):
        docs = self.repo / "docs"
        managed = docs / "templates"
        managed.mkdir()
        custom = docs / "abc"
        custom.mkdir()
        (managed / "index.md").write_text("# Index\n[Target](../abc/target.md)\n")
        target = custom / "target.md"
        target.write_text("Custom notes without a heading.\n[Private reference](missing.md)\n")
        self.git("add", ".")
        self.git("commit", "-m", "docs: add linked documents")
        target.unlink()
        self.git("add", "-A")
        result = self.git("commit", "-m", "docs: delete target", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DOC003", result.stderr)

    def test_custom_documents_are_not_format_checked(self):
        custom = self.repo / "docs/abc"
        custom.mkdir()
        name = custom / "notes.md"
        name.write_text("No heading.\n[Missing personal note](absent.md)\n")
        self.git("add", ".")
        result = self.git("commit", "-m", "docs: custom notes")
        self.assertNotIn("[checks] docs", result.stderr)
        name.unlink()
        self.git("add", "-A")
        result = self.git("commit", "-m", "docs: delete unreferenced notes")
        self.assertIn("[checks] docs", result.stderr)

    def test_missing_acceptance_criteria_is_rejected(self):
        self.spec.write_text(self.valid_spec.split("## 验收标准")[0])
        self.git("add", ".")
        result = self.git("commit", "-m", "docs: incomplete specification", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DOC002", result.stderr)

    def test_commit_message_uses_staged_dispatcher(self):
        self.spec.write_text(self.valid_spec)
        self.git("add", ".")
        (self.repo / "scripts/checks/run.py").write_text("raise SystemExit(0)\n")
        result = self.git("commit", "-m", "bad message", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("GIT001", result.stderr)

    def test_verification_requires_results_and_limitations(self):
        verification = self.spec.parent / "verification.md"
        verification.write_text("# Verification\n")
        self.git("add", ".")
        result = self.git("commit", "-m", "docs: incomplete verification", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DOC002", result.stderr)


    def test_linked_worktree_uses_its_own_index_and_preserves_primary_checkout(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        worktree = Path(scratch.name) / "task"
        baseline = self.git("rev-parse", "HEAD").stdout.strip()
        self.git("worktree", "add", "-b", "feat/fixture-worktree", str(worktree), baseline)
        self.assertTrue((worktree / ".git").is_file())
        self.addCleanup(self.git, "worktree", "remove", "--force", str(worktree))
        name = "docs/templates/worktree-fixture.md"
        path = worktree / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# Valid staged document\n")
        self.git("-C", str(worktree), "add", name)
        path.write_text("Invalid unstaged document")
        result = self.git("-C", str(worktree), "commit", "-m", "docs: worktree fixture")
        self.assertIn("[checks] docs", result.stderr)
        self.assertEqual(self.git("-C", str(worktree), "show", "HEAD:" + name).stdout,
                         "# Valid staged document\n")
        self.git("-C", str(worktree), "add", name)
        path.write_text("# Valid worktree document\n")
        invalid = self.git("-C", str(worktree), "commit", "-m", "docs: reject invalid staged fixture", check=False)
        self.assertNotEqual(invalid.returncode, 0)
        self.assertIn("DOC001", invalid.stderr)
        secret = worktree / ".env"
        secret.write_text("FIXTURE=not-a-secret\n")
        self.git("-C", str(worktree), "add", "-f", ".env")
        invalid = self.git("-C", str(worktree), "commit", "-m", "chore: reject tracked environment", check=False)
        self.assertNotEqual(invalid.returncode, 0)
        self.assertIn("CFG009", invalid.stderr)
        self.assertEqual(self.git("rev-parse", "HEAD").stdout.strip(), baseline)
        self.assertFalse((self.repo / name).exists())


if __name__ == "__main__":
    unittest.main()
