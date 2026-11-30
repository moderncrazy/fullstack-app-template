import ast
import unittest

from scripts.checks.python_metrics import measure_function, metric_diagnostics, physical_code_lines, severity


class PythonMetricsTests(unittest.TestCase):
    def test_exact_boundaries(self):
        for warn, block in ((250, 400), (50, 100), (10, 15), (3, 4)):
            self.assertIsNone(severity(warn, warn, block))
            self.assertEqual(severity(warn + 1, warn, block), "warning")
            self.assertEqual(severity(block, warn, block), "warning")
            self.assertEqual(severity(block + 1, warn, block), "error")

    def test_docstrings_comments_and_nested_function(self):
        source = 'def outer():\n    """doc\n    more"""\n    # comment\n\n    def inner():\n        return 1\n    return inner()\n'
        node = ast.parse(source).body[0]
        result = measure_function(node, physical_code_lines(source))
        self.assertEqual(result.lines, 2)
        self.assertEqual(result.complexity, 1)

    def test_complexity_and_elif_depth(self):
        source = 'def check(x):\n    if x and x > 1:\n        for item in x:\n            if item: pass\n    elif x:\n        pass\n    else:\n        pass\n'
        result = measure_function(ast.parse(source).body[0], physical_code_lines(source))
        self.assertEqual(result.complexity, 6)
        self.assertEqual(result.nesting, 3)

    def test_size_failure(self):
        source = "def huge():\n" + "    value = 1\n" * 100
        self.assertTrue(any(level == "error" and "SIZE002" in message for _, level, message in metric_diagnostics(source, ast.parse(source))))
