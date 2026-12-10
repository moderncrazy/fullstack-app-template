"""Deterministic selection for staged checks."""
import unittest

from scripts.checks.run import BACKEND, COMMANDS, FRONTEND
from scripts.ci.impact import selected_hook_tasks


def select(*paths):
    return selected_hook_tasks(paths, COMMANDS, BACKEND, FRONTEND)


class HookImpactTests(unittest.TestCase):
    def test_document_and_mixed_selection(self):
        self.assertEqual(select("README.md"), {"docs"})
        selected = select("backend/app/shared/new.py", "README.md")
        self.assertIn("backend-tests", selected)
        self.assertIn("docs", selected)
        self.assertNotIn("frontend-tests", selected)

    def test_engineering_and_lock_selection(self):
        for path in ("compose.yaml", "frontend/Dockerfile", "backend/uv.lock"):
            with self.subTest(path=path):
                self.assertIn("engineering-static", select(path))
                self.assertIn("toolchain", select(path))
        self.assertIn("dependency-lock", select("backend/uv.lock"))
        self.assertIn("backend-tests", select("compose.yaml"))

    def test_unmatched_extensions_have_no_extra_hook_tasks(self):
        self.assertEqual(select("abc/notes.md", "abc/install.sh", "unclassified.file"), set())
        self.assertEqual(select("abc/install.sh", "README.md"), {"docs"})

    def test_managed_document_scope_matches_existing_doc_gate(self):
        for path in ("docs/design/notes/target.md", "docs/templates/guide.md",
                     "docs/deployment/notes.md", "backend/README.md", "frontend/README.md"):
            with self.subTest(path=path):
                self.assertEqual(select(path), {"docs"})
        self.assertEqual(select("abc/notes.md", "abc/install.sh", "docs/abc/notes.md",
                                "docs/target.md", "development/notes.md", "backend/notes.md"), set())

    def test_global_mapping_applies_to_hooks(self):
        tasks = select("frontend/tests/setup.ts")
        self.assertTrue({"engineering-static", "toolchain", "dependency-lock"} <= tasks)
        self.assertIn("schema", tasks)

    def test_configuration_capability_crosses_language_boundary(self):
        tasks = select("frontend/config/application.yaml")
        self.assertIn("config-backend", tasks)
        self.assertIn("config-frontend", tasks)

    def test_architecture_scope(self):
        self.assertIn("architecture", select("docs/design/architecture/architecture.md"))
        self.assertIn("architecture", select("docs/standards/architecture.md"))
        self.assertIn("architecture", select("scripts/checks/architecture_doc_check.py"))
        self.assertNotIn("architecture", select("backend/app/features/order/domain/order.py"))
        self.assertNotIn("architecture", select("skills/architecture-review/SKILL.md"))
