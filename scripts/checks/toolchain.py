"""Check toolchain declarations and the installed runtimes without network access."""
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
DOCKER_IMAGE_MIRRORS = {
    "node": "docker.m.daocloud.io/library/node",
    "python": "docker.m.daocloud.io/library/python",
    "ghcr.io/astral-sh/uv": "ghcr.m.daocloud.io/astral-sh/uv",
}


def docker_versions(text, image):
    mirror = DOCKER_IMAGE_MIRRORS.get(image, image)
    pattern = rf"^FROM\s+(?:{re.escape(image)}|{re.escape(mirror)}):([^\s]+)"
    return re.findall(pattern, text, flags=re.MULTILINE | re.IGNORECASE)


def npm_metadata_errors(package, lock):
    root = lock.get("packages", {}).get("")
    if not isinstance(root, dict):
        return ["ENG002: frontend/package-lock.json missing root package metadata"]
    errors = []
    for key in ("name", "version", "engines", "dependencies", "devDependencies",
                "optionalDependencies", "peerDependencies"):
        if package.get(key) != root.get(key):
            errors.append(f"ENG002: frontend/package-lock.json root {key} differs from package.json")
    return errors


def application_version_errors(node, python, package, project, lock):
    errors = []
    major = int(node)
    py_major, py_minor = map(int, python.split("."))
    next_python = f"{py_major}.{py_minor + 1}"
    if package.get("engines", {}).get("node") != f">={major} <{major + 1}":
        errors.append("ENG001: frontend/package.json engines.node differs from .node-version")
    if project["project"]["requires-python"].replace(" ", "") != f">={python},<{next_python}":
        errors.append("ENG001: backend/pyproject.toml requires-python differs from .python-version")
    if lock.get("requires-python", "").replace(" ", "") != f"=={python}.*":
        errors.append("ENG002: backend/uv.lock Python constraint differs from .python-version")
    if project.get("tool", {}).get("mypy", {}).get("python_version") != python:
        errors.append("ENG001: mypy python_version differs from .python-version")
    return errors


def image_runtime_errors(node, python, nodefile, pyfile, compose):
    errors = []
    for image, dockerfile, expected in (("node", nodefile, node), ("python", pyfile, python)):
        versions = docker_versions(dockerfile, image)
        if not versions or any(tag.split("-")[0] != expected for tag in versions):
            errors.append(f"ENG001: {image} Dockerfile runtime differs from version file")
    postgres = compose.get("services", {}).get("db", {}).get("image", "")
    if not re.fullmatch(r"(?:docker\.io/library/)?postgres:17(?:\.\d+)?(?:-[\w.-]+)?", postgres):
        errors.append("ENG001: compose.yaml PostgreSQL runtime must be 17.x")
    return errors


def workflow_steps(workflow):
    steps = []
    for job in workflow.get("jobs", {}).values():
        steps.extend(job.get("steps", []))
    return steps


def workflow_runtime_errors(steps):
    errors = []
    declarations = (
        ("actions/setup-node", "node-version-file", "frontend/.node-version"),
        ("actions/setup-python", "python-version-file", "backend/.python-version"),
    )
    for action, version_key, filename in declarations:
        matches = [step for step in steps if step.get("uses", "").startswith(action + "@")]
        if not matches:
            errors.append(f"ENG001: verify workflow missing {action}")
        for step in matches:
            options = step.get("with", {})
            if options.get(version_key) != filename or options.get(version_key.removesuffix("-file")):
                errors.append(f"ENG001: {action} must read {filename}")
    return errors


def workflow_uv_errors(steps, pyfile):
    uv = docker_versions(pyfile, "ghcr.io/astral-sh/uv")
    uv_steps = [step for step in steps if step.get("uses", "").startswith("astral-sh/setup-uv@")]
    if len(uv) != 1 or not re.fullmatch(r"\d+\.\d+\.\d+", uv[0]) or not uv_steps:
        return ["ENG001: uv image and CI require explicit matching versions"]
    if any(str(step.get("with", {}).get("version")) != uv[0] for step in uv_steps):
        return ["ENG001: CI uv version differs from backend Dockerfile"]
    return []


def runtime_declaration_errors(node, python, package, project, lock, nodefile, pyfile, workflow, compose):
    errors = application_version_errors(node, python, package, project, lock)
    errors.extend(image_runtime_errors(node, python, nodefile, pyfile, compose))
    steps = workflow_steps(workflow)
    errors.extend(workflow_runtime_errors(steps))
    errors.extend(workflow_uv_errors(steps, pyfile))
    return errors


def runtime_errors(node, python, uv):
    errors = []
    if f"{sys.version_info.major}.{sys.version_info.minor}" != python:
        errors.append(f"ENG001: installed Python must be {python}.x")
    node_version = subprocess.check_output(["node", "--version"], text=True).strip()
    if not node_version.startswith(f"v{node}."):
        errors.append(f"ENG001: installed Node must be {node}.x")
    uv_version = subprocess.check_output(["uv", "--version"], text=True).split()
    if len(uv_version) < 2 or uv_version[1] != uv:
        errors.append(f"ENG001: installed uv must match build/CI version {uv}")
    return errors


def check(root):
    node = (root / "frontend/.node-version").read_text().strip()
    python = (root / "backend/.python-version").read_text().strip()
    if not re.fullmatch(r"\d+", node) or not re.fullmatch(r"\d+\.\d+", python):
        return ["ENG001: version files must contain Node major and Python major.minor"]
    package = json.loads((root / "frontend/package.json").read_text())
    npm_lock = json.loads((root / "frontend/package-lock.json").read_text())
    project = tomllib.loads((root / "backend/pyproject.toml").read_text())
    lock = tomllib.loads((root / "backend/uv.lock").read_text())
    nodefile = (root / "frontend/Dockerfile").read_text()
    pyfile = (root / "backend/Dockerfile").read_text()
    workflow = yaml.safe_load((root / ".github/workflows/verify.yml").read_text())
    compose = yaml.safe_load((root / "compose.yaml").read_text())
    errors = npm_metadata_errors(package, npm_lock)
    errors.extend(runtime_declaration_errors(node, python, package, project, lock,
                                             nodefile, pyfile, workflow, compose))
    if not errors:
        errors.extend(runtime_errors(node, python, docker_versions(pyfile, "ghcr.io/astral-sh/uv")[0]))
    return errors


def main():
    try:
        errors = check(ROOT)
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError, yaml.YAMLError) as exc:
        print(f"ENG001/ENG002: unable to verify toolchain declarations: {exc}", file=sys.stderr)
        return 1
    for error in errors:
        print(error, file=sys.stderr)
    if errors:
        return 1
    print("ENG001/ENG002: toolchain and lock declarations consistent")
    return 0


if __name__ == "__main__":
    sys.exit(main())
