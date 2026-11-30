"""AST function metrics; nested declarations are measured independently."""
import ast
import io
import tokenize
from dataclasses import dataclass

FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
DECLARATIONS = (*FUNCTIONS, ast.ClassDef)
SKIP_TOKENS = {tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT,
               tokenize.DEDENT, tokenize.ENDMARKER, tokenize.ENCODING}
BLOCKS = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.TryStar,
          ast.Match, ast.With, ast.AsyncWith)


@dataclass
class Metrics:
    lines: int = 0
    complexity: int = 1
    nesting: int = 0


def docstring_span(node):
    if node.body and isinstance(node.body[0], ast.Expr):
        expression = node.body[0].value
        if isinstance(expression, ast.Constant) and isinstance(expression.value, str):
            return set(range(expression.lineno, expression.end_lineno + 1))
    return set()


def physical_code_lines(source):
    lines = set()
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type not in SKIP_TOKENS:
            lines.update(range(token.start[0], token.end[0] + 1))
    return lines


def descendants(node):
    for child in ast.iter_child_nodes(node):
        if isinstance(child, DECLARATIONS):
            continue
        yield child
        yield from descendants(child)


def nested_spans(node):
    for child in ast.iter_child_nodes(node):
        if isinstance(child, DECLARATIONS):
            yield from range(child.lineno, child.end_lineno + 1)
        else:
            yield from nested_spans(child)


def decision_count(node):
    if isinstance(node, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler, ast.IfExp)):
        return 1
    if isinstance(node, ast.BoolOp):
        return len(node.values) - 1
    if isinstance(node, ast.comprehension):
        return 1 + len(node.ifs)
    if isinstance(node, ast.match_case):
        if isinstance(node.pattern, ast.MatchAs) and node.pattern.pattern is None and node.guard is None:
            return 0
        return 1
    return 0


def nesting_depth(node, depth=0):
    if isinstance(node, DECLARATIONS):
        return depth
    current = depth
    if isinstance(node, BLOCKS):
        current += 1
    maximum = current
    for child in ast.iter_child_nodes(node):
        child_depth = current
        if isinstance(node, ast.If) and child in node.orelse and isinstance(child, ast.If) and child.col_offset == node.col_offset:
            # An elif has the same indentation as its if; an if inside else is nested.
            child_depth = depth
        maximum = max(maximum, nesting_depth(child, child_depth))
    return maximum


def measure_function(node, code_lines):
    measured = set(range(node.lineno, node.end_lineno + 1)) & code_lines
    measured -= docstring_span(node)
    measured -= set(nested_spans(node))
    metrics = Metrics(lines=len(measured))
    for child in descendants(node):
        metrics.complexity += decision_count(child)
    for statement in node.body:
        metrics.nesting = max(metrics.nesting, nesting_depth(statement))
    return metrics


def severity(value, warn, block):
    if value > block:
        return "error"
    if value > warn:
        return "warning"
    return None


def metric_diagnostics(source, tree):
    code_lines = physical_code_lines(source)
    for node in ast.walk(tree):
        if not isinstance(node, FUNCTIONS):
            continue
        metrics = measure_function(node, code_lines)
        for rule, label, value, warn, block in (
            ("SIZE002", "effective lines", metrics.lines, 50, 100),
            ("SIZE003", "cyclomatic complexity", metrics.complexity, 10, 15),
            ("SIZE004", "control nesting", metrics.nesting, 3, 4),
        ):
            level = severity(value, warn, block)
            if level is not None:
                yield node.lineno, level, f"{rule}: {node.name} {label}={value} (warn>{warn}, block>{block})"
