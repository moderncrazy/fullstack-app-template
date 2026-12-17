"""Determine delivery scope from actual repository changes and active Wiki links."""
from functools import lru_cache

from scripts.wiki.documents import ID, WIKI_ROOT, markdown_lines, parse_document
from scripts.wiki.git_context import git, ensure_history, head_commit, repository, resolve_base
from .catalog import LIB, decode, refs, scope


def snapshots(root, rev):
    if not rev:
        return
    names = git(root, "ls-tree", "-r", "--name-only", rev, "--", LIB)
    for path in names.splitlines():
        if path.endswith(".jsonl"):
            yield path, git(root, "show", rev + ":" + path)


def previous_rows(root, rev):
    for path, data in snapshots(root, rev):
        for line in data.splitlines():
            try:
                yield decode(line), path
            except ValueError:
                continue


@lru_cache(maxsize=256)
def identifiers(root, rev):
    return {case["id"] for case, _ in previous_rows(root, rev) if isinstance(case.get("id"), str)}


def historical(root, rev):
    if not rev:
        return set()
    ensure_history(root)
    # Each historical ID is introduced on an added JSONL line. Include merges.
    patch = git(root, "log", "-m", "--full-history", "--format=", "-p", "--no-renames",
                "--no-ext-diff", "--no-textconv", "--unified=0", rev, "--", LIB)
    result = set()
    for line in patch.splitlines():
        if line.startswith("+") and line[1:].lstrip().startswith("{"):
            try:
                name = decode(line[1:]).get("id")
            except ValueError:
                continue
            if isinstance(name, str):
                result.add(name)
    return result


def retired_ids(root, base):
    head = head_commit(root)
    if not base:
        return set()
    blocked = historical(root, base) - identifiers(root, base)
    if not head or base == head:
        return blocked
    # Examine each changed revision, including source commits behind a merge.
    revisions = git(root, "rev-list", "--full-history", base + ".." + head, "--", LIB)
    for rev in revisions.splitlines():
        parents = git(root, "show", "-s", "--format=%P", rev).split()
        prior = set().union(*(identifiers(root, parent) for parent in parents))
        blocked.update(prior - identifiers(root, rev))
    return blocked


def policy(root, env):
    hook = "WIKI_GIT_ROOT" in env
    pr = env.get("GITHUB_EVENT_NAME") == "pull_request" or bool(env.get("CI_MERGE_REQUEST_IID"))
    push = env.get("GITHUB_EVENT_NAME") == "push" or env.get("CI_PIPELINE_SOURCE") == "push"
    if hook:
        return "hook", resolve_base(root)
    if pr:
        rev = env.get("CI_MERGE_REQUEST_DIFF_BASE_SHA") or env.get("WIKI_BASE")
        if not rev or set(rev) == {"0"}:
            raise ValueError("missing delivery base")
        base = resolve_base(root, rev)
        git(root, "merge-base", "--is-ancestor", base, "HEAD")
        return "pr", base
    if push:
        return "push", resolve_base(root)
    return "local", resolve_base(root)


def changed(root, base):
    repo = repository(root)
    if not base:
        return set()
    names = git(repo, "diff", "--no-renames", "--name-only", base, "--",
                WIKI_ROOT, LIB, "development/tasks")
    return set(names.splitlines())


def spec_seeds(spec):
    ids = set()
    if spec.is_file():
        for _, line in markdown_lines(spec.read_text(encoding="utf-8")):
            ids.update(ID.findall(line))
    return ids


def wiki_seeds(index, files, repo, base):
    seeds = set()
    for path in files:
        doc = index.by_path.get(path)
        if doc and doc.identifier:
            seeds.add(doc.identifier)
        if path.startswith(WIKI_ROOT + "/") and path.endswith(".md"):
            old = git(repo, "show", base + ":" + path, check=False)
            if old:
                seeds.add(parse_document(path, old).identifier)
        if path.startswith("development/tasks/") and path.endswith("/spec.md"):
            seeds.update(spec_seeds(index.root / path))
    return seeds - {""}


def affected(index, records, base):
    if not base:
        return index.active_ids()
    repo = repository(index.root)
    files = changed(index.root, base)
    seeds = wiki_seeds(index, files, repo, base)
    old = {case.get("id"): case for case, _ in previous_rows(repo, base)}
    new = {case["id"]: case for case, _, _ in records}
    for key in old.keys() | new.keys():
        if old.get(key) == new.get(key):
            continue
        for case in (old.get(key), new.get(key)):
            if case:
                seeds.update(name.split("#")[0] for name in refs(case))
    return set(scope(index, seeds))
