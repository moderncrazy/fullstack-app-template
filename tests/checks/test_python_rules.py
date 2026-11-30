import unittest

from scripts.checks.python_rules import inspect_source


class PythonRulesTests(unittest.TestCase):
    def assert_rule(self, source, rule, business=False):
        self.assertTrue(any(message.startswith(rule) for _, message in inspect_source(source, business)))

    def test_protocol_forms(self):
        sources = (
            "from typing import Protocol\nclass Repo(Protocol): pass",
            "import typing as t\nclass Repo(t.Protocol): pass",
            "from typing_extensions import Protocol as P\nclass Repo(P[T]): pass",
            "from typing import Protocol as P\nBase = P\nclass Repo(Base): pass",
            "from typing import Protocol as P\nfrom typing_extensions import Protocol as Q\nBase = P\nBase = Q\nclass Repo(Base): pass",
        )
        for source in sources:
            with self.subTest(source=source):
                self.assert_rule(source, "PY001")

    def test_plain_classes_and_framework_inheritance(self):
        source = "from pydantic import BaseModel\nclass Row(BaseModel): pass\nclass Repo: pass"
        self.assertEqual(inspect_source(source, business=True), [])

    def test_business_multiple_inheritance(self):
        self.assert_rule("class Repo(A, B): pass", "PY002", business=True)

    def test_expression_restrictions(self):
        self.assert_rule("f = lambda x: x", "PY003")
        self.assert_rule("x = a if b else c", "PY003")
        self.assert_rule("x = [a for a in b for c in d]", "PY004")
        self.assert_rule("x = [[a for a in b] for b in c]", "PY004")
        self.assertEqual(inspect_source("x = [a for a in b]\ny = a and b"), [])

    def test_exception_and_dynamic_execution(self):
        self.assert_rule("try: pass\nexcept: pass", "PY005")
        self.assert_rule("eval('1')", "PY006")
        self.assert_rule("from builtins import exec as run\nrun('1')", "PY006")
        self.assertEqual(inspect_source("try: pass\nexcept ValueError: raise"), [])

    def test_transitive_protocol_and_type_requirements(self):
        source = "from typing import Protocol as P\nclass Base(P): pass\nclass Child(Base): pass"
        errors = inspect_source(source, business=True)
        self.assertEqual([line for line, message in errors if message.startswith("PY001")], [2, 3])
        self.assert_rule("def run(order):\n    return order", "PY008", business=True)
        self.assert_rule("from typing import Any as A\ndef run(order: A) -> None: pass", "PY008", business=True)

    def test_short_circuit_side_effect_and_exception_swallow(self):
        self.assert_rule("valid and write()", "PY009", business=True)
        self.assert_rule("try: work()\nexcept ValueError: pass", "PY010", business=True)
        self.assertEqual(inspect_source("def ready(value: bool) -> bool:\n    return value and value", business=True), [])
