import base64
import hashlib
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class ApplicationHooks(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.repo = Path(scratch.name)
        ignore = shutil.ignore_patterns(".env", ".venv", "node_modules", ".output", ".nitro", ".tanstack",
                                        "logs", "__pycache__", ".pytest_cache", ".mypy_cache", "test-results")
        for name in (".githooks", ".github", "scripts", "backend", "frontend", "docs", "development", "skills"):
            shutil.copytree(ROOT / name, self.repo / name, ignore=ignore)
        for name in ("e2e", "wiki", "api"):
            shutil.copytree(ROOT / "tests" / name, self.repo / "tests" / name, ignore=ignore)
        for name in ("README.md", "AGENTS.md", ".gitignore", ".dockerignore", ".gitlab-ci.yml", ".template.json", "compose.yaml", "Makefile", ".env.example"):
            shutil.copyfile(ROOT / name, self.repo / name)
        self.git("init", "-q")
        self.git("config", "user.name", "Scaffold Verification")
        self.git("config", "user.email", "verification@example.invalid")
        self.git("add", ".")
        self.git("commit", "-qm", "chore: create fixture")
        self.git("config", "core.hooksPath", ".githooks")
        (self.repo / ".git/info/exclude").write_text("/backend/.venv\n/frontend/node_modules\n")
        for name in ("backend/.venv", "frontend/node_modules"):
            source = ROOT / name
            self.assertTrue(source.is_dir(), f"Missing locked dependencies: {name}")
            (self.repo / name).symlink_to(source.resolve(), target_is_directory=True)

    def git(self, *args, check=True, extra_env=None):
        environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        if extra_env:
            environment.update(extra_env)
        return subprocess.run(
            ["git", *args], cwd=self.repo, text=True, capture_output=True, check=check,
            env=environment,
        )

    def spec(self):
        path = self.repo / "development/tasks/fixture/spec.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# Test\n## Problem Statement\ntest\n## Implementation Decisions\ntest\n"
                        "## Acceptance Criteria\ntest\n## Testing Decisions\ntest\n## Out of Scope\ntest\n")

    def test_mixed_commit_checks_staged_code_not_worktree(self):
        source = self.repo / "backend/app/shared/fixture.py"
        source.parent.mkdir(parents=True, exist_ok=True)
        self.spec()
        source.write_text("def value() -> int:\n    return 1\n")
        self.git("add", "development/tasks/fixture/spec.md", "backend/app/shared/fixture.py")
        source.write_text("bad = lambda: 1\n")
        result = self.git("commit", "-m", "feat: valid staged code", check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr.count("[checks] docs"), 1)
        self.assertEqual(result.stderr.count("[checks] api"), 1)
        self.assertIn("[checks] backend-tests", result.stderr)
        self.git("add", "backend/app/shared/fixture.py")
        source.write_text("def value() -> int:\n    return 1\n")
        result = self.git("commit", "-m", "feat: invalid staged code", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("PY003", result.stderr)

    def test_yaml_only_drift_rejects_commit(self):
        contract = self.repo / "docs/design/api/openapi.yaml"
        contract.write_text(contract.read_text().replace("operationId: health", "operationId: differentHealth"))
        self.git("add", "docs/design/api/openapi.yaml")
        result = self.git("commit", "-m", "docs: change API contract", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("API001", result.stderr)

    def test_schema_only_drift_rejects_commit(self):
        schema = self.repo / "docs/design/database/schema.sql"
        schema.write_text(schema.read_text().replace("created_at timestamptz", "extra text,\n    created_at timestamptz"))
        self.git("add", "docs/design/database/schema.sql")
        result = self.git("commit", "-m", "docs: change schema", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DB003", result.stderr)

    def test_dependency_preparation_failure_rejects_commit(self):
        (self.repo / "backend/.venv").unlink()
        bin_dir = self.repo / ".git/test-bin"
        bin_dir.mkdir()
        uv = bin_dir / "uv"
        uv.write_text("#!/bin/sh\nprintf 'fixture: dependency preparation failed\\n' >&2\nexit 78\n")
        uv.chmod(0o755)
        source = self.repo / "backend/app/shared/fixture.py"
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text("def value() -> int:\n    return 1\n")
        self.git("add", "backend/app/shared/fixture.py")
        environment = {"PATH": str(bin_dir) + os.pathsep + os.environ["PATH"]}
        result = self.git("commit", "-m", "feat: require dependencies", check=False, extra_env=environment)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("fixture: dependency preparation failed", result.stderr)

    def test_real_hook_rejects_staged_secret_not_worktree(self):
        fixture = self.repo / "backend/app/shared/credential_fixture.py"
        fixture.parent.mkdir(parents=True, exist_ok=True)
        # Deterministic, synthetic high-entropy value; not a real credential.
        # Avoid sequential alphabets and documentation paths that scanners
        # may legitimately allowlist.
        digest = hashlib.sha256(b"fullstack synthetic scanner regression").digest()
        suffix = base64.b64encode(digest).decode().replace("+", "A").replace("/", "B")[:36]
        token = "gh" + "p_" + suffix
        fixture.write_text('token = "' + token + '"\n')
        name = str(fixture.relative_to(self.repo))
        self.git("add", name)
        fixture.write_text("def value() -> int:\n    return 1\n")
        result = self.git("commit", "-m", "feat: staged credential fixture", check=False)
        self.assertNotEqual(result.returncode, 0, result.stderr)
        self.assertRegex(result.stderr.lower(), r"leaks found: [1-9]\d*")
        self.assertNotIn(token, result.stderr)
        self.git("add", name)
        result = self.git("commit", "-m", "feat: safe staged content", check=False)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_local_dotenv_cannot_be_committed(self):
        (self.repo / "backend/.env").write_text("DATABASE_URL=private-fixture\n")
        self.git("add", "-f", "backend/.env")
        result = self.git("commit", "-m", "chore: commit local configuration", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("CFG009", result.stderr)

    def test_invalid_yaml_is_rejected_by_hook(self):
        path = self.repo / "backend/config/application.yaml"
        path.write_text(path.read_text().replace("APP_PORT:8000", "APP_PORT:invalid"))
        self.git("add", "backend/config/application.yaml")
        result = self.git("commit", "-m", "fix: change configuration", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("invalid configuration", result.stderr)

    def test_generated_example_drift_is_rejected_by_hook(self):
        path = self.repo / "backend/.env.example"
        path.write_text(path.read_text() + "LOG_RETENTION_DAYS=30\n")
        self.git("add", "backend/.env.example")
        result = self.git("commit", "-m", "fix: modify environment example", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("CFG010", result.stderr)

    def test_strict_python_type_error_blocks_real_commit(self):
        source = self.repo / "backend/app/shared/typed_value.py"
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text("def value() -> int:\n    return 'not an integer'\n")
        self.git("add", "backend/app/shared/typed_value.py")
        result = self.git("commit", "-m", "feat: invalid return type", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Incompatible return value type", result.stderr)

    def test_missing_chain_blocks_real_commit(self):
        source = self.repo / "backend/app/features/system/api/status.py"
        text = source.read_text()
        source.write_text(text.replace('"""@chain\n      step app.infrastructure.schemas.responses.success_response\n      result HTTP 200\n    """', '"""Health endpoint."""'))
        self.git("add", "backend/app/features/system/api/status.py")
        result = self.git("commit", "-m", "fix: remove required chain", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("CHAIN001", result.stderr)

    def test_forbidden_dependency_blocks_real_commit(self):
        source = self.repo / "backend/app/shared/invalid_import.py"
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text("from app.features.system.repositories.postgres import ping_database\n")
        self.git("add", "backend/app/shared/invalid_import.py")
        result = self.git("commit", "-m", "feat: invalid dependency", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ARCH004", result.stderr)

    def wiki_rule(self, name, status):
        path = self.repo / ("docs/requirements/rules/" + name + ".md")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("---\nid: RULE-GLOBAL-001\ntype: rule\ntitle: Fixture rule\nstatus: "
                        + status + "\n---\n# Fixture rule\n## 规则目标\n目标。\n## 适用范围\n范围。\n"
                        "## 触发条件\n触发。\n## 规则定义\n定义。\n## 业务约束\n约束。\n## 结果及例外\n结果。\n")
        return path

    def wiki_index(self, target=None):
        path = self.repo / "docs/requirements/index.md"
        text = "# Requirements Wiki\n[项目概述](overview.md)\n[领域术语](glossary.md)\n"
        if target:
            text += "[RULE-GLOBAL-001 Fixture rule](rules/" + target + ".md)：摘要。\n"
        path.write_text(text)

    def test_wiki_move_preserves_unchanged_historical_spec(self):
        path = self.wiki_rule("old", "active")
        self.wiki_index("old")
        self.spec()
        spec = self.repo / "development/tasks/fixture/spec.md"
        link = "[RULE-GLOBAL-001 Fixture rule](../../../docs/requirements/rules/old.md)"
        spec.write_text(spec.read_text() + "\n## Requirement References\n" + link + "\n")
        self.git("add", "docs/requirements", "development/tasks/fixture/spec.md")
        first = self.git("commit", "-m", "docs: establish knowledge and task", check=False)
        self.assertEqual(first.returncode, 0, first.stderr)
        path.rename(path.with_name("new.md"))
        self.wiki_index("new")
        self.git("add", "-A", "docs/requirements")
        moved = self.git("commit", "-m", "docs: move knowledge", check=False)
        self.assertEqual(moved.returncode, 0, moved.stderr)
        spec.write_text(spec.read_text() + "\nRULE-GLOBAL-999\n")
        self.git("add", "development/tasks/fixture/spec.md")
        invalid = self.git("commit", "-m", "docs: invalid current task", check=False)
        self.assertNotEqual(invalid.returncode, 0)
        self.assertTrue("WIKI016" in invalid.stderr or "DOC003" in invalid.stderr, invalid.stderr)

    def test_wiki_history_and_staged_content(self):
        path = self.wiki_rule("draft", "draft")
        self.git("add", "docs/requirements")
        result = self.git("commit", "-m", "docs: create draft", check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        path.unlink()
        self.git("add", "-A", "docs/requirements")
        result = self.git("commit", "-m", "docs: discard draft", check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        new_path = self.wiki_rule("other", "draft")
        self.git("add", "docs/requirements")
        new_path.write_text(new_path.read_text().replace("RULE-GLOBAL-001", "RULE-GLOBAL-002"))
        result = self.git("commit", "-m", "docs: reject reused staged ID", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("WIKI003", result.stderr)

    def test_wiki_contract_drift_is_rejected(self):
        path = self.wiki_rule("contract", "active")
        path.write_text(path.read_text() + "\noperationId:health\n")
        self.wiki_index("contract")
        self.git("add", "docs/requirements")
        result = self.git("commit", "-m", "docs: link existing operation", check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        contract = self.repo / "docs/design/api/openapi.yaml"
        contract.write_text(contract.read_text().replace("operationId: health", "operationId: removedHealth"))
        self.git("add", "docs/design/api/openapi.yaml")
        result = self.git("commit", "-m", "docs: drift referenced API", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("WIKI013", result.stderr)


    def test_api_explicit_response_model_required_even_when_inferred_schema_matches(self):
        route = self.repo / "backend/app/features/system/api/status.py"
        original = route.read_text()
        route.write_text(original.replace("response_model=StatusResponse, ", "", 1))
        self.git("add", str(route.relative_to(self.repo)))
        # Valid worktree must not hide the invalid staged route declaration.
        route.write_text(original)
        result = self.git("commit", "-m", "fix: remove explicit API response model", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("API009", result.stderr)

    def test_api_frontend_bypass_blocks_staged_commit(self):
        path = self.repo / "frontend/src/features/system/pages/bypass.ts"
        path.write_text('export function load() { return fetch("/api/status") }\n')
        self.git("add", str(path.relative_to(self.repo)))
        result = self.git("commit", "-m", "feat: bypass API client", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("API020", result.stderr)

    def test_dao_type_drift_blocks_staged_commit(self):
        path = self.repo / "backend/app/infrastructure/database/dao/service_metadata.py"
        original = path.read_text()
        path.write_text(original.replace("id: int", "id: str"))
        self.git("add", str(path.relative_to(self.repo)))
        path.write_text(original)
        result = self.git("commit", "-m", "fix: invalid DAO field type", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DB006", result.stderr)

    def test_invalid_staged_test_quality_and_ac_are_blocked(self):
        cases = (
            ("backend/tests/unit/test_fixture.py", "def test_fixture():\n    assert True\n",
             "TEST002"),
            ("frontend/tests/fixture.test.ts",
             "import test from 'node:test'\ntest.only('fixture', () => verify())\n", "TEST007"),
            ("backend/tests/unit/test_fixture.py",
             'def test_fixture():\n    """@ac FEAT-MISSING-001#AC-001"""\n    verify()\n', "TEST005"),
        )
        for name, source, rule in cases:
            with self.subTest(rule=rule):
                path = self.repo / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(source)
                self.git("add", name)
                path.write_text("")
                result = self.git("commit", "-m", "test: reject invalid staged test", check=False)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(rule, result.stderr)
                self.git("reset", "-q", "HEAD", "--", name)
                path.unlink()

    def test_wiki_only_change_revalidates_existing_test_ac(self):
        knowledge = self.wiki_rule("fixture", "active")
        knowledge.write_text(knowledge.read_text() + "\n## 验收标准\n### AC-001 Fixture\nVerify.\n")
        self.wiki_index("fixture")
        path = self.repo / "backend/tests/unit/test_fixture.py"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('def test_fixture():\n    """@ac RULE-GLOBAL-001#AC-001"""\n    assert len("fixture") == 7\n')
        self.git("add", "docs/requirements", str(path.relative_to(self.repo)))
        result = self.git("commit", "-m", "test: establish fixture acceptance reference", check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        original = knowledge.read_text()
        knowledge.write_text(original.replace("### AC-001", "### AC-002"))
        self.git("add", str(knowledge.relative_to(self.repo)))
        knowledge.write_text(original)
        result = self.git("commit", "-m", "docs: reject removed acceptance reference", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("TEST005", result.stderr)
        self.assertNotIn("[checks] backend-tests", result.stderr)
        self.assertNotIn("[checks] frontend-tests", result.stderr)
