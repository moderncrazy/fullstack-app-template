"""Deterministic Python test diagnostics; no test or application execution."""
import ast
import sys
from pathlib import Path

if __package__:
    from .python_rules import imported_aliases, qualified
else:
    from python_rules import imported_aliases, qualified

FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
SKIPS = {"pytest.skip", "pytest.xfail", "pytest.mark.skip", "pytest.mark.xfail",
         "unittest.skip", "unittest.expectedFailure"}
CONDITIONAL = {"pytest.mark.skipif", "unittest.skipIf", "unittest.skipUnless"}


def unittest_classes(tree, aliases):
    classes = {"unittest.TestCase", "unittest.IsolatedAsyncioTestCase"}
    nodes = [node for node in tree.body if isinstance(node, ast.ClassDef)]
    changed = True
    while changed:
        changed = False
        for node in nodes:
            if node.name not in classes and any(qualified(base, aliases) in classes for base in node.bases):
                classes.add(node.name)
                changed = True
    return classes


def is_test_function(node):
    return isinstance(node, FUNCTIONS) and node.name.startswith("test_")


def test_functions(tree, aliases):
    classes = unittest_classes(tree, aliases)
    for node in tree.body:
        if is_test_function(node):
            yield node, False
        if isinstance(node, ast.ClassDef) and (node.name.startswith("Test") or node.name in classes):
            for method in node.body:
                if is_test_function(method):
                    yield method, node.name in classes


def empty_statement(node):
    if isinstance(node, ast.Pass):
        return True
    if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
        return True
    if isinstance(node, ast.Return):
        return node.value is None or isinstance(node.value, ast.Constant)
    return False


def scoped_nodes(node):
    yield node
    for child in ast.iter_child_nodes(node):
        if not isinstance(child, (*FUNCTIONS, ast.ClassDef, ast.Lambda)):
            yield from scoped_nodes(child)


def equality_rule(left, right):
    if isinstance(left, ast.Constant) and isinstance(right, ast.Constant):
        if left.value == right.value:
            return "TEST002: literal equality is always true"
    if isinstance(left, ast.Name) and isinstance(right, ast.Name) and left.id == right.id:
        return "TEST003: assertion compares a value with itself"
    return None


def truth_rule(node, expected=True):
    if isinstance(node, ast.Constant) and bool(node.value) == expected:
        return "TEST002: constant assertion is always true"
    if expected and isinstance(node, ast.Compare) and len(node.ops) == 1:
        if isinstance(node.ops[0], (ast.Eq, ast.Is)):
            return equality_rule(node.left, node.comparators[0])
    return None


def unittest_rule(node):
    if not isinstance(node.func, ast.Attribute) or not node.args:
        return None
    owner = node.func.value
    if not isinstance(owner, ast.Name) or owner.id != "self":
        return None
    method = node.func.attr
    if method in {"assertTrue", "assertFalse"}:
        return truth_rule(node.args[0], method == "assertTrue")
    if method in {"assertEqual", "assertIs"} and len(node.args) >= 2:
        return equality_rule(node.args[0], node.args[1])
    return None


def valid_conditional_skip(node, name):
    if not isinstance(node, ast.Call) or not node.args:
        return False
    condition = node.args[0]
    if isinstance(condition, ast.Constant):
        # Only a literal condition which never skips is harmless.
        return name == "unittest.skipUnless" and condition.value is True or (
            name != "unittest.skipUnless" and condition.value is False)
    reasons = [item.value for item in node.keywords if item.arg == "reason"]
    if len(node.args) > 1 and name.startswith("unittest."):
        reasons.append(node.args[1])
    return any(isinstance(reason, ast.Constant) and isinstance(reason.value, str)
               and reason.value.strip() for reason in reasons)


def explicit_reason(node):
    reasons = [item.value for item in node.keywords if item.arg == "reason"]
    if node.args:
        reasons.append(node.args[0])
    return any(isinstance(reason, ast.Constant) and isinstance(reason.value, str)
               and reason.value.strip() for reason in reasons)


def guarded_runtime_skip(node, parents):
    if not isinstance(node, ast.Call) or not explicit_reason(node):
        return False
    child = node
    while child in parents:
        parent = parents[child]
        if isinstance(parent, (*FUNCTIONS, ast.ClassDef, ast.Lambda)):
            return False
        if isinstance(parent, ast.If) and not isinstance(parent.test, ast.Constant):
            if child in parent.body or child in parent.orelse:
                return True
        child = parent
    return False


def skip_rule(node, aliases, parents):
    target = node
    if isinstance(node, ast.Call):
        target = node.func
    name = qualified(target, aliases)
    if name in {"pytest.skip", "self.skipTest"} and guarded_runtime_skip(node, parents):
        return None
    if name in SKIPS or name == "self.skipTest":
        return "TEST006: unconditional skip or expected failure is not allowed"
    if name in CONDITIONAL and not valid_conditional_skip(node, name):
        return "TEST006: conditional skip requires a nonconstant condition and explicit reason"
    return None


def assertion_diagnostics(function, is_unittest):
    if all(empty_statement(node) for node in function.body):
        yield function.lineno, "TEST001: empty test body"
    for statement in function.body:
        for node in scoped_nodes(statement):
            message = None
            if isinstance(node, ast.Assert):
                message = truth_rule(node.test)
            elif is_unittest and isinstance(node, ast.Call):
                message = unittest_rule(node)
            if message:
                yield node.lineno, message


def bare_decorators(node):
    if not isinstance(node, (*FUNCTIONS, ast.ClassDef)):
        return
    for decorator in node.decorator_list:
        if not isinstance(decorator, ast.Call):
            yield decorator


def bare_marks(node):
    if isinstance(node, ast.Assign):
        targets = node.targets
    elif isinstance(node, ast.AnnAssign):
        targets = [node.target]
    else:
        return
    if not any(isinstance(target, ast.Name) and target.id == "pytestmark" for target in targets):
        return
    value = node.value
    if isinstance(value, (ast.List, ast.Tuple)):
        for item in value.elts:
            if not isinstance(item, ast.Call):
                yield item
    elif value is not None and not isinstance(value, ast.Call):
        yield value


def skip_candidates(tree):
    # Calls and bare decorators/pytestmark entries, not arbitrary imports.
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            yield node
        yield from bare_decorators(node)
        yield from bare_marks(node)


def skip_diagnostics(tree, aliases):
    parents = {}
    for parent in ast.walk(tree):
        for child in ast.iter_child_nodes(parent):
            parents[child] = parent
    for node in skip_candidates(tree):
        message = skip_rule(node, aliases, parents)
        if message:
            yield node.lineno, message


def inspect_source(source):
    tree = ast.parse(source)
    aliases = imported_aliases(tree)
    errors = list(skip_diagnostics(tree, aliases))
    for function, is_unittest in test_functions(tree, aliases):
        errors.extend(assertion_diagnostics(function, is_unittest))
    return sorted(set(errors))


def test_sources(root):
    for directory in ("backend/tests", "tests"):
        for path in sorted((root / directory).rglob("*.py")):
            if path.name.startswith("test_") or path.name.endswith("_test.py") or path.name == "conftest.py":
                yield path


def main():
    root = Path(__file__).resolve().parents[2]
    failed = False
    for path in test_sources(root):
        for line, message in inspect_source(path.read_text(encoding="utf-8")):
            print(f"{path.relative_to(root)}:{line}: {message}", file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
