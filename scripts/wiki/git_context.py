"""Git context shared by staged snapshot checks and current working tree checks."""
import os
import subprocess
from pathlib import Path


def git(root, *args, check=True):
    environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    result = subprocess.run(["git", "-C", str(root), *args], env=environment,
                            text=True, capture_output=True, check=check)
    return result.stdout


def repository(root):
    return Path(os.environ.get("WIKI_GIT_ROOT", str(root)))


def head_commit(root):
    return git(root, "rev-parse", "--verify", "HEAD", check=False).strip()


def resolve_base(root, supplied=None):
    base = supplied or os.environ.get("WIKI_BASE", "")
    if base and set(base) == {"0"}:
        return ""
    if base:
        return git(root, "rev-parse", "--verify", base + "^{commit}").strip()
    return head_commit(root)


def ensure_history(root):
    if git(root, "rev-parse", "--is-shallow-repository").strip() == "true":
        raise ValueError("WIKI003: shallow Git history; fetch complete history")


def changed_specs(root, git_root, base):
    if "WIKI_CHANGED_SPECS" in os.environ:
        import json
        return json.loads(os.environ["WIKI_CHANGED_SPECS"])
    candidates = set()
    if base:
        candidates.update(git(git_root, "diff", "--name-only", "--no-renames", base, "--", "development/tasks").splitlines())
    else:
        candidates.update(git(git_root, "ls-files", "--", "development/tasks").splitlines())
    candidates.update(git(git_root, "ls-files", "--others", "--exclude-standard", "--", "development/tasks").splitlines())
    return sorted(path for path in candidates if path.endswith("/spec.md") and (root / path).is_file())


def task_document(path):
    return path.startswith("development/tasks/") and path.endswith(("/spec.md", "/verification.md"))
