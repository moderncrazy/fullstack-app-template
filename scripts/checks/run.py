import os
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path.cwd()
if '__file__' in globals():
    ROOT = Path(__file__).resolve().parents[2]
PYTHON = sys.executable

COMMANDS = {
    "docs": [PYTHON, "scripts/checks/documents.py"],
    "architecture": [PYTHON, "scripts/checks/architecture_doc_check.py"],
    "architecture-tests": [PYTHON, "-m", "unittest", "discover", "-s", "tests/architecture", "-v"],
    "engineering-static": ["backend/.venv/bin/python", "scripts/checks/engineering.py"],
    "toolchain": ["backend/.venv/bin/python", "scripts/checks/toolchain.py"],
    "dependency-lock": ["uv", "lock", "--check", "--offline"],
    "test-cases": ["backend/.venv/bin/python", "scripts/checks/test_cases.py"],
    "case-regression": ["backend/.venv/bin/python", "-m", "unittest", "discover", "-s", "tests/checks/test_cases"],
    "wiki": ["backend/.venv/bin/python", "scripts/checks/wiki.py"],
    "wiki-tests": ["backend/.venv/bin/python", "-m", "unittest", "discover", "-s", "tests/wiki", "-v"],
    "python-rules": [PYTHON, "scripts/checks/python_rules.py"],
    "python-tests": [PYTHON, "scripts/checks/python_tests.py"],
    "python-dependencies": [PYTHON, "scripts/checks/python_dependencies.py"],
    "python-types": [".venv/bin/python", "-m", "mypy"],
    "config-python": [PYTHON, "scripts/checks/configuration.py"],
    "config-backend": ["backend/.venv/bin/python", "scripts/checks/configuration_backend.py"],
    "config-frontend": ["node", "frontend/scripts/check-config.mjs"],
    "config-typescript": ["node", "scripts/checks/configuration.mjs"],
    "checker-tests": [PYTHON, "-m", "unittest", "discover", "-s", "tests/checks", "-v"],
    "api": ["backend/.venv/bin/python", "scripts/checks/api.py"],
    "api-tests": ["backend/.venv/bin/python", "-m", "unittest", "discover", "-s", "tests/api", "-v"],
    "schema": ["backend/.venv/bin/python", "scripts/checks/contracts.py", "schema"],
    "types-generated": ["sh", "scripts/checks/generated.sh"],
    "typescript-rules": ["node", "scripts/checks/typescript_rules.mjs"],
    "typescript-tests": ["node", "scripts/checks/ts_test_rules.mjs"],
    "typescript-dependencies": ["node", "scripts/checks/ts_dependencies.mjs"],
    "chains": ["backend/.venv/bin/python", "scripts/checks/chains.py"],
    "frontend-types": ["npm", "--prefix", "frontend", "run", "check"],
    "backend-tests": [".venv/bin/python", "-m", "pytest", "-q"],
    "frontend-tests": ["npm", "--prefix", "frontend", "test"],
}
HOOK_ONLY = {"engineering-static", "toolchain", "dependency-lock"}
STATIC = tuple(task for task in COMMANDS if task not in HOOK_ONLY | {"backend-tests", "frontend-tests"})
TESTS = ("backend-tests", "frontend-tests")
BACKEND = {"wiki", "chains", "python-rules", "python-tests", "python-dependencies", "python-types", "config-python", "config-backend", "api", "schema", "backend-tests"}
FRONTEND = {"wiki", "chains", "api", "typescript-rules", "typescript-tests", "typescript-dependencies", "config-frontend", "config-typescript", "types-generated", "frontend-types", "frontend-tests"}


def selected(paths: list[str]) -> set[str]:
    # This function executes only inside the staged snapshot for real hooks.
    from scripts.ci.impact import selected_hook_tasks
    return selected_hook_tasks(paths, COMMANDS, BACKEND, FRONTEND, ROOT)


def run(tasks: set[str], root: Path, documents: list[str] | None = None) -> None:
    for task, command in COMMANDS.items():
        if task not in tasks:
            continue
        cwd = root
        if task in {"backend-tests", "python-types", "dependency-lock"}:
            cwd = root / "backend"
        # Scan all managed document links, including references to deleted targets.
        print(f"[checks] {task}", flush=True)
        subprocess.run(command, cwd=cwd, check=True)


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=ROOT)


def matches(snapshot: Path, paths: list[str]) -> bool:
    return all((ROOT / name).is_file() and (snapshot / name).is_file()
               and (ROOT / name).read_bytes() == (snapshot / name).read_bytes() for name in paths)


def prepare_dependencies(snapshot: Path, tasks: set[str]) -> None:
    if tasks & {"case-regression", "test-cases", "api", "schema", "config-backend", "backend-tests", "python-types", "chains", "wiki", "wiki-tests", "api-tests", "engineering-static", "toolchain", "dependency-lock"}:
        target = snapshot / "backend/.venv"
        if target.exists() or target.is_symlink():
            raise RuntimeError("GIT002: dependency directories must not be committed: backend/.venv")
        current = ROOT / "backend/.venv"
        if current.is_dir() and matches(snapshot, ["backend/uv.lock", "backend/pyproject.toml", "backend/.python-version"]):
            (snapshot / "backend/.venv").symlink_to(current, target_is_directory=True)
        else:
            subprocess.run(["uv", "sync", "--locked"], cwd=snapshot / "backend", check=True)
    if tasks & {"types-generated", "frontend-types", "config-frontend", "config-typescript", "typescript-rules", "typescript-tests", "typescript-dependencies", "frontend-tests", "chains", "wiki", "wiki-tests"}:
        target = snapshot / "frontend/node_modules"
        if target.exists() or target.is_symlink():
            raise RuntimeError("GIT002: dependency directories must not be committed: frontend/node_modules")
        current = ROOT / "frontend/node_modules"
        if current.is_dir() and matches(snapshot, ["frontend/package-lock.json", "frontend/package.json"]):
            (snapshot / "frontend/node_modules").symlink_to(current, target_is_directory=True)
        else:
            subprocess.run(["npm", "ci"], cwd=snapshot / "frontend", check=True)


def reject_tracked_dotenv() -> None:
    if not (ROOT / ".git").exists():
        return
    for raw in git("ls-files", "-z").split(b"\0"):
        if not raw:
            continue
        name = Path(os.fsdecode(raw)).name
        if name == ".env" or (name.startswith(".env.") and name != ".env.example"):
            raise RuntimeError("CFG009: do not commit local .env files")


def snapshot_environment(paths: list[str]) -> dict[str, str]:
    environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    base = subprocess.run(["git", "rev-parse", "--verify", "HEAD"], cwd=ROOT, capture_output=True, text=True)
    environment["WIKI_GIT_ROOT"] = str(ROOT)
    environment["CASE_STAGED"] = "\n".join(paths)
    environment["WIKI_BASE"] = base.stdout.strip()
    environment["WIKI_CHANGED_SPECS"] = json.dumps([path for path in paths if path.endswith("/spec.md")])
    environment["WIKI_CHANGED_TASKS"] = json.dumps([path for path in paths if path.startswith("development/tasks/")])
    return environment


def staged() -> None:
    reject_tracked_dotenv()
    paths = [os.fsdecode(path) for path in git("diff", "--cached", "--no-renames", "--name-only", "-z").split(b"\0") if path]
    if not paths:
        return
    tree = git("write-tree").decode().strip()
    subprocess.run(["gitleaks", "git", "--staged", "--redact=100", "--no-banner", "."], cwd=ROOT, check=True)
    with tempfile.TemporaryDirectory(prefix="fullstack-index-") as directory:
        snapshot = Path(directory)
        git("checkout-index", "--all", "--force", f"--prefix={snapshot}/")
        if tree != git("write-tree").decode().strip():
            raise RuntimeError("Git index changed while the proposed commit was being read")
        environment = snapshot_environment(paths)
        environment.pop("GITHUB_EVENT_NAME", None)
        environment.pop("GITHUB_EVENT_PATH", None)
        environment.pop("GITLAB_CI", None)
        plan = subprocess.check_output(
            [PYTHON, "-m", "scripts.checks.run", "plan", json.dumps(paths)],
            cwd=snapshot, env=environment, text=True,
        )
        tasks = set(json.loads(plan))
        # A managed document may reference any file, including unmanaged
        # auxiliary data. Renames are represented as deletion plus addition.
        if git("diff", "--cached", "--no-renames", "--diff-filter=D", "--name-only", "-z"):
            tasks.add("docs")
        prepare_dependencies(snapshot, tasks)
        documents = [path for path in paths if path.endswith(".md")]
        subprocess.run(
            [PYTHON, "scripts/checks/run.py", "snapshot", ",".join(sorted(tasks)), *documents],
            cwd=snapshot, check=True, env=environment,
        )
        if tree != git("write-tree").decode().strip():
            raise RuntimeError("Git index changed during validation")


def commit_message(path: Path) -> int:
    message = path.read_text().splitlines()
    if message and re.fullmatch(
        r"(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\([a-z0-9._/-]+\))?!?: \S.*",
        message[0],
    ):
        return 0
    print("GIT001: use type(optional-scope): description", file=sys.stderr)
    return 1


if __name__ == "__main__":
    mode = sys.argv[1]
    try:
        if mode == "staged":
            staged()
        elif mode == "plan":
            print(json.dumps(sorted(selected(json.loads(sys.argv[2])))))
        elif mode == "snapshot":
            run(set(sys.argv[2].split(",")), ROOT, sys.argv[3:])
        elif mode == "message":
            sys.exit(commit_message(Path(sys.argv[2])))
        elif mode == "check":
            reject_tracked_dotenv()
            run(set(STATIC), ROOT)
        elif mode == "api":
            run({"api", "types-generated", "frontend-types", "typescript-dependencies"}, ROOT)
        elif mode == "wiki":
            run({"wiki"}, ROOT)
        elif mode == "static-quality":
            reject_tracked_dotenv()
            run(set(STATIC) - {"case-regression", "checker-tests", "wiki-tests", "api-tests", "architecture", "architecture-tests"}, ROOT)
        elif mode == "checker-regression":
            run({"case-regression", "checker-tests", "wiki-tests", "api-tests"}, ROOT)
        elif mode == "test":
            run(set(TESTS), ROOT)
        elif mode == "test-check":
            run({"python-tests", "typescript-tests"}, ROOT)
            subprocess.run(["backend/.venv/bin/python", "scripts/checks/test_references.py"], cwd=ROOT, check=True)
        elif mode == "test-backend":
            run({"backend-tests"}, ROOT)
        elif mode == "test-frontend":
            run({"frontend-tests"}, ROOT)
    except subprocess.CalledProcessError as exc:
        sys.exit(exc.returncode)
