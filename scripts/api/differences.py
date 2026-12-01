"""Exact structural contract differences, preserving list order."""
from dataclasses import dataclass

from .documents import pointer_part


@dataclass(frozen=True)
class Difference:
    kind: str
    path: str
    expected: object
    actual: object


def mapping_differences(expected, actual, path):
    for key in sorted(expected.keys() | actual.keys()):
        target = path + "/" + pointer_part(key)
        if key not in actual:
            yield Difference("MISSING", target, expected[key], None)
        elif key not in expected:
            yield Difference("UNEXPECTED", target, None, actual[key])
        else:
            yield from differences(expected[key], actual[key], target)


def sequence_differences(expected, actual, path):
    for index in range(max(len(expected), len(actual))):
        target = path + "/" + str(index)
        if index >= len(actual):
            yield Difference("MISSING", target, expected[index], None)
        elif index >= len(expected):
            yield Difference("UNEXPECTED", target, None, actual[index])
        else:
            yield from differences(expected[index], actual[index], target)


def differences(expected, actual, path=""):
    if isinstance(expected, dict) and isinstance(actual, dict):
        yield from mapping_differences(expected, actual, path)
    elif isinstance(expected, list) and isinstance(actual, list):
        yield from sequence_differences(expected, actual, path)
    elif type(expected) is not type(actual) or expected != actual:
        # JSON numeric integers and floats with the same value are equivalent.
        if isinstance(expected, (int, float)) and isinstance(actual, (int, float)):
            if not isinstance(expected, bool) and not isinstance(actual, bool) and expected == actual:
                return
        yield Difference("MISMATCH", path or "/", expected, actual)
