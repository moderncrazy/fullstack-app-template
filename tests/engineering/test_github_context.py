"""Actual Git merge candidates must be compared with the matching event baseline."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.ci.git_diff import change_paths
from scripts.ci.github_context import event_context, verify_checkout


def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root, text=True, stderr=subprocess.DEVNULL).strip()


def commit(root, name):
    (root / name).write_text(name)
    git(root, "add", name)
    git(root, "commit", "-qm", "test: " + name)
    return git(root, "rev-parse", "HEAD")


def merge(root):
    git(root, "merge", "--no-ff", "-m", "test: candidate merge", "feature")
    return git(root, "rev-parse", "HEAD")


class GitHubContextTests(unittest.TestCase):
    def test_updated_target_recomputes_actual_merge_base(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            git(root, "init", "-q", "-b", "dev")
            git(root, "config", "user.name", "Verification")
            git(root, "config", "user.email", "verification@example.invalid")
            base = commit(root, "base")
            git(root, "checkout", "-qb", "feature")
            source = commit(root, "feature")
            git(root, "checkout", "-q", "dev")
            first = merge(root)
            initial = change_paths(root, base, first)
            verify_checkout(root, initial, self.environment(root, base, source, first), source)
            self.assertTrue(initial["reliable"])
            git(root, "reset", "--hard", base)
            updated = commit(root, "updated-target")
            second = merge(root)
            stale = change_paths(root, base, second)
            verify_checkout(root, stale, self.environment(root, base, source, second), source)
            self.assertFalse(stale["reliable"])
            actual = change_paths(root, updated, second)
            env = self.environment(root, updated, source, second)
            self.assertEqual(event_context(env), ("dev", updated, source))
            verify_checkout(root, actual, env, source)
            self.assertTrue(actual["reliable"])
            self.assertEqual(actual["paths"], ["feature"])
            env["GITHUB_SHA"] = first
            with self.assertRaises(ValueError):
                verify_checkout(root, actual, env, source)

    def environment(self, root, base, source, head):
        event = root / "event.json"
        event.write_text(json.dumps({"pull_request": {
            "base": {"ref": "dev", "sha": base}, "head": {"sha": source},
        }}))
        return {"GITHUB_EVENT_NAME": "pull_request", "GITHUB_EVENT_PATH": str(event),
                "GITHUB_SHA": head, "IMPACT_BASE": "untrusted"}
