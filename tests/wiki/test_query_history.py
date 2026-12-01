import argparse
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.wiki.documents import WIKI_ROOT
from scripts.wiki.git_context import git
from scripts.wiki.identifiers import historical_issues, history_ids, next_identifier
from scripts.wiki.index import KnowledgeIndex
from scripts.wiki.impact import traverse
from scripts.wiki.references import Reference
from scripts.wiki.query import parser, query


class QueryHistoryTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        git(self.root, "init", "-q")
        git(self.root, "config", "user.email", "fixture@example.invalid")
        git(self.root, "config", "user.name", "Fixture")
        self.write("index.md", "# Index\n")
        self.write("overview.md", "# Overview\n")
        self.write("glossary.md", "# Glossary\n")
        self.commit("root")

    def write(self, relative, content):
        path = self.root / WIKI_ROOT / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def commit(self, message):
        git(self.root, "add", ".")
        git(self.root, "commit", "-qm", message)
        return git(self.root, "rev-parse", "HEAD").strip()

    def draft(self, path, identifier, status="draft"):
        return self.write(path, f"---\nid: {identifier}\ntype: rule\ntitle: Rule\nstatus: {status}\n---\n# Rule\n")

    def test_deleted_draft_id_cannot_be_reused(self):
        path = self.draft("rules/first.md", "RULE-GLOBAL-001")
        self.commit("draft")
        path.unlink()
        baseline = self.commit("discard")
        index = KnowledgeIndex.load(self.root)
        self.assertEqual(next_identifier(index, "rule", "global", history_ids(self.root, baseline)), "RULE-GLOBAL-002")
        self.draft("rules/another.md", "RULE-GLOBAL-001")
        self.assertTrue(any("reused" in item.message for item in historical_issues(KnowledgeIndex.load(self.root), self.root, baseline)))

    def test_move_keeps_id_and_deletion_of_active_fails(self):
        path = self.draft("rules/first.md", "RULE-GLOBAL-001", "active")
        baseline = self.commit("active")
        path.rename(path.with_name("new.md"))
        index = KnowledgeIndex.load(self.root)
        self.assertEqual(list(historical_issues(index, self.root, baseline)), [])
        path.with_name("new.md").unlink()
        index = KnowledgeIndex.load(self.root)
        self.assertTrue(any("retained" in issue.message for issue in historical_issues(index, self.root, baseline)))

    def test_query_commands_and_default_active(self):
        self.draft("rules/current.md", "RULE-GLOBAL-001", "active")
        self.draft("rules/draft.md", "RULE-GLOBAL-002")
        self.write("index.md", "# Index\n[RULE-GLOBAL-001 Rule](rules/current.md)\n")
        index = KnowledgeIndex.load(self.root)
        expected = {
            "list": ["list"], "get": ["get", "RULE-GLOBAL-001"],
            "search": ["search", "Rule"], "references": ["references", "RULE-GLOBAL-001"],
            "backlinks": ["backlinks", "RULE-GLOBAL-001"], "impact": ["impact", "RULE-GLOBAL-001"],
            "next-id": ["next-id", "--type", "rule", "--module", "global"],
        }
        results = {}
        for name, arguments in expected.items():
            args = parser().parse_args(arguments + ["--json"])
            results[name] = json.loads(json.dumps(query(index, args)))
        self.assertEqual(len(results["list"]), 1)
        self.assertIn("content", results["get"])
        self.assertEqual(len(results["search"]), 1)
        self.assertEqual(results["backlinks"][0]["kind"], "index_entry")
        self.assertEqual(results["impact"]["impacts"][0]["target"], WIKI_ROOT + "/index.md")
        self.assertEqual(results["next-id"]["id"], "RULE-GLOBAL-003")
        self.assertEqual(git(self.root, "status", "--porcelain"), " M docs/requirements/index.md\n?? docs/requirements/rules/\n")

    def test_cycle_and_index_fanout(self):
        edges = [
            Reference("A", "B", "wiki_link", "a.md", 2),
            Reference("B", "A", "wiki_link", "b.md", 2),
            Reference("Index", "A", "index_entry", "index.md", 3),
            Reference("Index", "Unrelated", "index_entry", "index.md", 4),
        ]
        items = traverse(edges, "A")
        self.assertEqual({item["target"] for item in items}, {"B", "Index"})
        self.assertTrue(all(item["path"] for item in items))
