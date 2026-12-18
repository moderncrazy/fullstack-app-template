"""GitLab must execute the original discovery set exactly once."""
import unittest
from pathlib import Path

import yaml

from scripts.ci.gitlab_checkers import checker_suite


def case_ids(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from case_ids(item)
        else:
            yield item.id()


class GitLabCheckerTests(unittest.TestCase):
    def test_matrix_partitions_original_discovery(self):
        _, config = yaml.safe_load_all(Path(".gitlab-ci.yml").read_text())
        parts = config["checkers"]["parallel"]["matrix"][0]["CHECKER_PART"]
        self.assertEqual(parts.count("engineering"), 1)
        original = unittest.TestLoader().discover("tests/checks")
        actual = []
        for part in parts:
            if part == "engineering":
                continue
            ids = list(case_ids(checker_suite(part)))
            self.assertTrue(ids, part)
            for name in ids:
                self.assertEqual(name.startswith("test_hook_contracts."), part.startswith("hooks-"))
            actual.extend(ids)
        self.assertCountEqual(actual, case_ids(original))
