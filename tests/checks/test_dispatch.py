import unittest

from scripts.checks.run import COMMANDS, selected


class DispatchTests(unittest.TestCase):
    def test_docs_only(self):
        self.assertEqual(selected(["development/tasks/test/spec.md"]), {"docs", "wiki"})

    def test_mixed_tasks_use_full_affected_union(self):
        paths = [
            "development/tasks/test/spec.md", "backend/app/main.py", "frontend/src/router.tsx",
            "docs/design/api/openapi.yaml", "docs/design/database/schema.sql",
        ]
        self.assertEqual(selected(paths), {
            "docs", "api", "schema", "types-generated", "frontend-types",
            "python-rules", "python-tests", "python-dependencies", "python-types", "config-python", "config-backend", "config-frontend", "config-typescript",
            "backend-tests", "frontend-tests", "typescript-rules", "typescript-tests", "typescript-dependencies", "chains", "wiki",
        })

    def test_unknown_document_path_fails_safe(self):
        tasks = selected(["docs/unknown/config.yaml"])
        # Preserve every applicable gate; recursive Hook fixtures run in CI.
        self.assertEqual(tasks, set(COMMANDS) - {"checker-tests"})

    def test_configuration_triggers_affected_checks(self):
        self.assertIn("config-backend", selected(["backend/config/application.yaml"]))
        self.assertIn("config-frontend", selected(["frontend/.env.example"]))
        self.assertIn("config-typescript", selected(["frontend/config/application.yaml"]))

    def test_knowledge_changes_check_chain_references(self):
        self.assertEqual(selected(["docs/requirements/modules/order/index.md"]), {"docs", "chains", "wiki"})
