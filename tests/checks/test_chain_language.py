import unittest

from scripts.checks.chain_language import validate_markers


class ChainLanguageTests(unittest.TestCase):
    def check(self, text, required="@chain"):
        return validate_markers(text, required, {"app.example.call": 1}, {("GET", "/ready")}, {"FEAT-ORDER-001"})

    def test_valid_chain_and_contracts(self):
        self.assertEqual(self.check(
            "@chain\n  step app.example.call\n    boundary GET /ready\n  branch available\n    result HTTP 200\n"
            "@logic reserve stock\n  requirement FEAT-ORDER-001\n"
            "@concurrency\n  strategy lock\n  scope order\n  on_conflict retry"
        ), [])

    def test_missing_marker_and_invalid_indentation(self):
        self.assertTrue(self.check("")[0].startswith("CHAIN001"))
        self.assertTrue(any(error.startswith("CHAIN002") for error in self.check("@chain\n    result ok")))

    def test_missing_method_route_result(self):
        errors = self.check("@chain\n  step app.missing.call\n  branch missing\n    boundary GET /missing")
        for rule in ("CHAIN002", "CHAIN003", "CHAIN004"):
            self.assertTrue(any(error.startswith(rule) for error in errors), rule)

    def test_requirement_and_concurrency(self):
        self.assertTrue(self.check("@logic reserve\n  requirement FEAT-ORDER-999", "")[0].startswith("CHAIN005"))
        self.assertTrue(self.check("@concurrency\n  strategy lock", "")[0].startswith("CHAIN005"))
