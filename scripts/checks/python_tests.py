"""Deterministic Python test diagnostics (rule implementation follows target red tests)."""
import ast


def inspect_source(source):
    ast.parse(source)
    return []
