"""History of allocated error identities, using the real repository from staged hooks."""
import ast

from scripts.wiki.git_context import git, ensure_history, head_commit
from .errors import error_calls, read_definition
from .documents import Issue

PUBLIC = "backend/app/infrastructure/errors/definitions.py"
FEATURES = "backend/app/features"


def error_paths(root, commit):
    if not commit:
        return []
    names = git(root, "ls-tree", "-r", "--name-only", commit, "--", PUBLIC, FEATURES)
    return [name for name in names.splitlines() if name == PUBLIC or name.endswith("/domain/errors.py")]


def snapshot(root, commit):
    result = {}
    for path in error_paths(root, commit):
        module = "system"
        if path != PUBLIC:
            module = path.split("/")[3]
        content = git(root, "show", commit + ":" + path)
        for node in error_calls(content):
            entry = read_definition(node, module, path)
            result[entry.code] = entry.type
    return result


def known_history(root, revision):
    result = {}
    if not revision:
        return result
    commits = git(root, "log", "--full-history", "--format=%H", revision, "--", PUBLIC, FEATURES)
    for commit in commits.splitlines():
        for code, kind in snapshot(root, commit).items():
            result.setdefault(code, set()).add(kind)
    return result


def transition_issues(previous, current, known):
    types = {}
    for code, names in known.items():
        for name in names:
            types.setdefault(name, set()).add(code)
    for code, kind in current.items():
        location = "error code " + str(code)
        if code in previous:
            if previous[code] != kind:
                yield Issue("API012", location, "existing error identity changed")
        elif code in known:
            yield Issue("API012", location, "historical error code reused")
        if kind in types and types[kind] != {code}:
            yield Issue("API012", location, "historical error type reassigned")


def parent_state(root, commit):
    previous = {}
    known = {}
    parents = git(root, "show", "-s", "--format=%P", commit).split()
    for parent in parents:
        previous.update(snapshot(root, parent))
        for code, kinds in known_history(root, parent).items():
            known.setdefault(code, set()).update(kinds)
    return previous, known


def historical_issues(root, base, entries):
    ensure_history(root)
    head = head_commit(root)
    if head and head != base:
        revision = head
        if base:
            revision = base + ".." + head
        commits = git(root, "rev-list", "--full-history", "--reverse", revision, "--", PUBLIC, FEATURES)
        for commit in commits.splitlines():
            previous, known = parent_state(root, commit)
            yield from transition_issues(previous, snapshot(root, commit), known)
    current = {entry.code: entry.type for entry in entries}
    yield from transition_issues(snapshot(root, head), current, known_history(root, head))
