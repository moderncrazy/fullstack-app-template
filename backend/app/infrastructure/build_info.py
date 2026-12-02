"""Read build-time provenance, never runtime environment overrides."""
import json
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SHA = re.compile(r"(?:[0-9a-f]{40}|unknown)")


def read_build_info() -> tuple[str, str]:
    try:
        raw = (ROOT / "build-info.json").read_text(encoding="utf-8")
    except FileNotFoundError:
        project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        raw_version: object = project["project"]["version"]
        if not isinstance(raw_version, str):
            raise ValueError("invalid application version")
        return raw_version, "unknown"
    value: object = json.loads(raw)
    if not isinstance(value, dict) or set(value) != {"service", "version", "commit_sha"}:
        raise ValueError("invalid build information")
    version: object = value["version"]
    commit: object = value["commit_sha"]
    if value["service"] != "backend" or not isinstance(version, str) or not version:
        raise ValueError("invalid backend build information")
    if not isinstance(commit, str) or not SHA.fullmatch(commit):
        raise ValueError("invalid build commit")
    return version, commit
