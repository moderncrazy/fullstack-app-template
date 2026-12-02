"""Shared deterministic path selection for staged checks; CI extends this core."""
import fnmatch

ENGINEERING_PATHS = (
    "compose.yaml", "tests/e2e/*", ".dockerignore", ".gitignore", ".env.example",
    "*/Dockerfile", ".github/workflows/*", ".gitlab-ci.yml", "Makefile",
    "scripts/setup/*", "scripts/security/*", "scripts/checks/engineering*.py",
    "scripts/checks/toolchain.py", "tests/engineering/*",
)
LOCK_PATHS = (
    "backend/pyproject.toml", "backend/uv.lock", "backend/.python-version",
    "frontend/package.json", "frontend/package-lock.json", "frontend/.node-version",
)


def matches_path(path, patterns):
    return any(fnmatch.fnmatchcase(path, pattern) for pattern in patterns)


def document_tasks(path):
    tasks = {"docs"}
    if path.startswith("docs/requirements/"):
        tasks.update({"wiki", "chains"})
    if path.startswith("development/tasks/") and path.endswith("/spec.md"):
        tasks.add("wiki")
    return tasks


def path_tasks(path, commands, backend, frontend):
    if path.startswith("docs/requirements/") or path.endswith(".md"):
        return document_tasks(path)
    tasks = set()
    if path.startswith("backend/"):
        tasks.update(backend)
        if not path.startswith("backend/tests/"):
            tasks.update({"types-generated", "frontend-types"})
    elif path.startswith("frontend/"):
        tasks.update(frontend)
    elif path.startswith("docs/design/api/"):
        tasks.update(backend | frontend)
    elif path.startswith("docs/design/database/"):
        tasks.update(backend)
    elif matches_path(path, ENGINEERING_PATHS):
        tasks.update({"engineering-static", "toolchain", "dependency-lock", "python-rules", "docs"})
    else:
        tasks.update(commands)
    if matches_path(path, ENGINEERING_PATHS):
        tasks.update({"engineering-static", "toolchain"})
    if matches_path(path, LOCK_PATHS):
        tasks.update({"engineering-static", "toolchain", "dependency-lock"})
    return tasks


def selected_hook_tasks(paths, commands, backend, frontend):
    tasks = set()
    for path in paths:
        tasks.update(path_tasks(path, commands, backend, frontend))
    # Tests that themselves execute Git hooks belong to complete CI, not a
    # nested invocation of a real hook. All ordinary static gates remain.
    tasks.discard("checker-tests")
    return tasks
