"""Shared path classification and capability closure for CI and staged checks."""
import fnmatch

from scripts.checks.documents import managed_document
from scripts.checks.architecture_markdown import missing_reference_change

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


def classify_path(path, registry, entries):
    if matches_path(path, registry["global_paths"]):
        return "global", set(entries)
    matched = {name for name, entry in entries.items()
               if matches_path(path, entry["paths"] + entry["test_paths"])}
    if matched:
        return "matched", matched
    if managed_document(path) or matches_path(path, registry["ordinary_paths"]):
        return "ordinary", set()
    if matches_path(path, registry["runtime_paths"]):
        # Managed runtime inputs may need engineering validation, not
        # unrelated regression tests of the checking machinery itself.
        names = {name for name, entry in entries.items() if entry["environment"] in {"unit", "resources"}}
        return "runtime", names
    return "unmanaged", set()


def add(reasons, name, reason):
    reasons.setdefault(name, set()).add(reason)


def all_suites(reasons, entries, reason):
    for name in entries:
        add(reasons, name, reason)


def path_selection(path, registry, entries, reasons):
    kind, names = classify_path(path, registry, entries)
    labels = {"global": "global change: ", "runtime": "unclassified managed runtime: ",
              "matched": "changed path: "}
    if kind == "unmanaged":
        add(reasons, "quality", "unmatched extension; regular gates only: " + path)
    for name in names:
        add(reasons, name, labels[kind] + path)


def propagate(reasons, entries):
    pending = list(reasons)
    while pending:
        dependency = pending.pop()
        for name, entry in entries.items():
            if dependency not in entry["depends_on"]:
                continue
            fresh = name not in reasons
            add(reasons, name, "depends on: " + dependency)
            if fresh:
                pending.append(name)


def document_tasks(path):
    tasks = {"docs"}
    if path.startswith("docs/requirements/"):
        tasks.update({"wiki", "chains", "test-cases"})
    if path.startswith("development/tasks/") and path.endswith("/spec.md"):
        tasks.add("wiki")
    return tasks


def path_tasks(path, commands, backend, frontend):
    if path.startswith("docs/testing/") or path in ("docs/templates/test-cases/example.jsonl", "docs/templates/test-cases/schema.json"):
        return {"test-cases"}
    if path.startswith(("scripts/test_cases/", "tests/checks/test_cases/")) or path == "scripts/checks/test_cases.py":
        return {"test-cases", "python-rules", "case-regression"}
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
    else:
        tasks.update(commands)
    if matches_path(path, ENGINEERING_PATHS):
        tasks.update({"engineering-static", "toolchain"})
    if matches_path(path, LOCK_PATHS):
        tasks.update({"engineering-static", "toolchain", "dependency-lock"})
    return tasks


def hook_capability_tasks(kind, capabilities):
    # Static checks for infrastructure changes must not depend on the path's
    # top-level language. Real resource and network suites stay in CI.
    tasks = set()
    if kind == "global":
        tasks.update({"engineering-static", "toolchain", "dependency-lock"})
    if "configuration" in capabilities:
        tasks.update({"config-python", "config-backend", "config-frontend", "config-typescript"})
    if "api" in capabilities:
        tasks.update({"api", "types-generated", "frontend-types"})
    if "database" in capabilities:
        tasks.add("schema")
    if "architecture" in capabilities or "architecture-checkers" in capabilities:
        tasks.add("architecture")
    return tasks


def selected_hook_tasks(paths, commands, backend, frontend, root=None):
    from scripts.ci.suite_registry import ROOT, load
    if root is None:
        root = ROOT
    registry, entries = load(root)
    tasks = set()
    architecture_required = False
    for path in paths:
        kind, capabilities = classify_path(path, registry, entries)
        if kind == "unmanaged":
            # The real staged credential scan happens before dispatch.
            continue
        tasks.update(path_tasks(path, commands, backend, frontend))
        if kind == "global" or capabilities & {"architecture", "architecture-checkers"}:
            architecture_required = True
        if kind in {"global", "matched", "runtime"}:
            reasons = {name: set() for name in capabilities}
            propagate(reasons, entries)
            tasks.update(hook_capability_tasks(kind, set(reasons)))
    # Tests that themselves execute Git hooks belong to complete CI, not a
    # nested invocation of a real hook. All ordinary static gates remain.
    if not any(p.startswith(("scripts/test_cases/", "tests/checks/test_cases/"))
               or p == "scripts/checks/test_cases.py" for p in paths):
        tasks.discard("case-regression")
    tasks.discard("checker-tests")
    tasks.discard("architecture-tests")
    if architecture_required or missing_reference_change(root, paths):
        tasks.add("architecture")
    else:
        tasks.discard("architecture")
    return tasks
