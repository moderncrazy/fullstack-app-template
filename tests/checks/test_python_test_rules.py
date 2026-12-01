"""Regression cases for deterministic Python test quality rules."""
import unittest

from scripts.checks.python_tests import inspect_source


class PythonTestRules(unittest.TestCase):
    def assert_rule(self, rule, source):
        diagnostics = inspect_source(source)
        self.assertTrue(any(message.startswith(rule + ":") for _, message in diagnostics), diagnostics)
        self.assertTrue(all(line > 0 for line, _ in diagnostics), diagnostics)

    def test_empty_test_bodies_are_rejected(self):
        for source in (
            "def test_empty():\n    pass\n",
            'def test_empty():\n    """description"""\n    ...\n',
            "import unittest as u\nclass Cases(u.TestCase):\n    def test_empty(self):\n        pass\n",
        ):
            with self.subTest(source=source):
                self.assert_rule("TEST001", source)

    def test_obviously_true_assertions_are_rejected(self):
        for statement in ("assert True", "assert 1 == 1", "self.assertTrue(True)", "self.assertEqual(2, 2)"):
            source = "import unittest\nclass Cases(unittest.TestCase):\n    def test_behavior(self):\n        " + statement
            with self.subTest(statement=statement):
                self.assert_rule("TEST002", source)

    def test_trivial_self_comparison_is_rejected(self):
        for statement in ("assert result == result", "self.assertEqual(result, result)"):
            source = "import unittest\nclass Cases(unittest.TestCase):\n    def test_behavior(self):\n        result = obtain()\n        " + statement
            with self.subTest(statement=statement):
                self.assert_rule("TEST003", source)

    def test_unapproved_skips_and_expected_failures_are_rejected(self):
        for source in (
            "import pytest\npytestmark = pytest.mark.skip\ndef test_behavior():\n    verify()",
            "import pytest\npytestmark = [pytest.mark.xfail]\ndef test_behavior():\n    verify()",
            "import pytest as p\n@p.mark.skip(reason='disabled')\ndef test_behavior():\n    verify()",
            "from pytest import mark as m\n@m.xfail(reason='broken')\ndef test_behavior():\n    verify()",
            "import pytest\n@pytest.mark.skipif(True, reason='disabled')\ndef test_behavior():\n    verify()",
            "import pytest\ndef test_behavior():\n    pytest.skip('disabled')",
            "import unittest as u\n@u.skip('disabled')\nclass Cases(u.TestCase):\n    def test_behavior(self):\n        verify()",
        ):
            with self.subTest(source=source):
                self.assert_rule("TEST006", source)

    def test_meaningful_assertions_and_helpers_are_allowed(self):
        source = """import pytest
from unittest import TestCase

def helper():
    pass

def test_behavior():
    result = obtain()
    assert result is not None
    verify_contract(result)
    with pytest.raises(ValueError):
        reject()

class Cases(TestCase):
    def test_behavior(self):
        self.assertEqual(actual(), expected())
        self.assertTrue(is_ready())

@pytest.mark.skipif(not supported(), reason="Requires a supported environment")
def test_supported():
    verify()

def test_runtime_environment():
    if not supported():
        pytest.skip("Requires a supported environment")
    verify()
"""
        self.assertEqual(inspect_source(source), [])
