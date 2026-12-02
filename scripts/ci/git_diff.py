"""Resolve actual Git comparison inputs, never equate failure with empty diff."""
import os
import subprocess


def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root, stderr=subprocess.DEVNULL)


def revision(root, ref):
    if not ref or set(ref) == {"0"}:
        return None
    try:
        return git(root, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()
    except subprocess.CalledProcessError:
        return None


def change_paths(root, base, head):
    result = {"base": revision(root, base), "head": revision(root, head), "paths": [], "reliable": False}
    if not result["head"] or not result["base"]:
        return result
    try:
        git(root, "merge-base", "--is-ancestor", result["base"], result["head"])
        raw = git(root, "diff", "--no-renames", "--name-only", "-z", result["base"], result["head"])
        result["paths"] = sorted(set(os.fsdecode(path) for path in raw.split(b"\0") if path))
        result["reliable"] = True
    except subprocess.CalledProcessError:
        pass
    return result
