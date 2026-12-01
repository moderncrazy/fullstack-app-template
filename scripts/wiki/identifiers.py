"""Historical ID lookup and change validation from actual Git object history."""
import os
import re
import subprocess
from pathlib import Path

from .documents import WIKI_ROOT, Issue, front_matter
from .structure import valid_identifier, TYPES


def git(root, *args, check=True):
    # Hooks carry GIT_INDEX_FILE/GIT_DIR; explicit root must select real repository.
    environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    return subprocess.run(["git", "-C", str(root), *args], env=environment,
                          text=True, capture_output=True, check=check).stdout


def repository(root):
    return Path(os.environ.get("WIKI_GIT_ROOT", str(root)))


def resolve_base(root, supplied=None):
    base = supplied or os.environ.get("WIKI_BASE", "")
    if base:
        return git(root, "rev-parse", "--verify", base + "^{commit}").strip()
    return git(root, "rev-parse", "--verify", "HEAD", check=False).strip()


def ensure_history(root):
    if git(root, "rev-parse", "--is-shallow-repository").strip() == "true":
        raise ValueError("WIKI003: shallow Git history; fetch complete history")


def snapshot(root, commit):
    result = {}
    if not commit:
        return result
    paths = git(root, "ls-tree", "-r", "--name-only", commit, "--", WIKI_ROOT)
    for path in paths.splitlines():
        if not path.endswith(".md"):
            continue
        text = git(root, "show", commit + ":" + path)
        if not text.startswith("---\n"):
            continue
        try:
            metadata, _, _ = front_matter(text)
        except (ValueError, TypeError):
            continue
        identifier = metadata.get("id")
        if isinstance(identifier, str) and valid_identifier(identifier, metadata.get("type")):
            result[identifier] = (path, metadata.get("status"))
    return result


def history_ids(root, revision):
    if not revision:
        return set()
    ensure_history(root)
    result = set()
    revisions = git(root, "log", "--format=%H", revision, "--", WIKI_ROOT).splitlines()
    for commit in revisions:
        result.update(snapshot(root, commit))
    return result


def current_ids(index):
    return {identifier: (doc.path, doc.status) for identifier, doc in index.by_id.items()}


def transition_issues(previous, current, retired):
    for identifier, (path, status) in previous.items():
        if identifier not in current and status != "draft":
            yield Issue("WIKI003", path, 1, "confirmed ID must be retained/deprecated: " + identifier)
        if identifier in current and status == "deprecated" and current[identifier][1] != "deprecated":
            yield Issue("WIKI003", current[identifier][0], 1, "deprecated ID cannot be reassigned/reactivated: " + identifier)
    for identifier in current.keys() - previous.keys():
        if identifier in retired:
            yield Issue("WIKI003", current[identifier][0], 1, "historical ID reused: " + identifier)


def historical_issues(index, git_root, base):
    ensure_history(git_root)
    previous = snapshot(git_root, base)
    known = history_ids(git_root, base)
    # Validate all reachable commits between the selected base and HEAD, not just tip.
    head = resolve_base(git_root, "HEAD")
    if head and base and head != base:
        commits = git(git_root, "rev-list", "--reverse", "--ancestry-path", base + ".." + head).splitlines()
        for commit in commits:
            state = snapshot(git_root, commit)
            yield from transition_issues(previous, state, known)
            known.update(state)
            previous = state
    yield from transition_issues(previous, current_ids(index), known)


def next_identifier(index, kind, module, history):
    prefix = TYPES[kind]
    if kind != "decision":
        if not module:
            raise ValueError("--module is required")
        code = module.upper().replace("_", "-")
        if not re.fullmatch(r"[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*", code):
            raise ValueError("invalid module name")
        prefix += "-" + code
    occupied = set(index.by_id) | history
    if kind == "module":
        if prefix in occupied:
            raise ValueError("module ID already allocated; use a distinct module name")
        return prefix
    pattern = re.compile(re.escape(prefix) + r"-(\d+)$")
    maximum = 0
    for name in occupied:
        match = pattern.fullmatch(name)
        if match:
            maximum = max(maximum, int(match.group(1)))
    return f"{prefix}-{maximum + 1:03d}"
