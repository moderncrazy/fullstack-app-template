"""Run npm and Trivy, preserve valid reports and apply the agreed severity gate."""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
import shutil

if __package__:
    from .review_findings import print_review
else:
    from review_findings import print_review

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / ".security-reports"


def scanner_diagnostics(stderr):
    # Vulnerability scanner diagnostics only; do not print JSON reports,
    # registry URLs, authorization headers or environment values.
    for line in stderr.splitlines()[-20:]:
        if not re.search(r"\b(?:FATAL|ERROR)\b", line):
            continue
        safe = re.sub(r"(?i)https?://\S+", "[URL REDACTED]", line)
        safe = re.sub(r"(?i)(authorization|password|token|secret|api[_-]?key|credential)\s*[:=].*", r"\1=[REDACTED]", safe)
        print(safe[:1000], file=sys.stderr)


def report(command, name, cwd, valid_status):
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True)
    if result.returncode not in valid_status:
        if command[0] == "trivy":
            scanner_diagnostics(result.stderr)
        raise ValueError(f"{name}: scanner failed (exit {result.returncode}); scan incomplete")
    try:
        data = json.loads(result.stdout)
    except ValueError:
        raise ValueError(f"{name}: scanner did not return valid JSON; scan incomplete") from None
    if not isinstance(data, dict) or "error" in data:
        raise ValueError(f"{name}: scanner reported an error; scan incomplete")
    return data, result.returncode


def save_report(name, data):
    REPORTS.mkdir(mode=0o700, exist_ok=True)
    path = REPORTS / (name + ".json")
    with path.open("w", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2)
        stream.write("\n")


def summarize(name, counts):
    print(f"{name}: " + ", ".join(f"{key}={value}" for key, value in sorted(counts.items())))
    if counts.get("high", 0):
        print(f"WARNING: {name} High findings require assessment before merge/release", file=sys.stderr)
    if counts.get("unknown", 0):
        print(f"WARNING: {name} unknown severity requires assessment", file=sys.stderr)
    if counts.get("critical", 0):
        print(f"BLOCKER: {name} Critical vulnerability findings", file=sys.stderr)
        return False
    return True


def npm_audit():
    command = ["npm", "audit", "--package-lock-only", "--include=dev",
               "--audit-level=critical", "--json"]
    data, status = report(command, "npm", ROOT / "frontend", {0, 1})
    counts = data.get("metadata", {}).get("vulnerabilities")
    if not isinstance(counts, dict) or not isinstance(data.get("vulnerabilities"), dict):
        raise ValueError("npm: missing vulnerability metadata; scan incomplete")
    for key in ("info", "low", "moderate", "high", "critical"):
        if not isinstance(counts.get(key), int) or counts[key] < 0:
            raise ValueError("npm: invalid vulnerability counts; scan incomplete")
    if status != int(counts["critical"] > 0):
        raise ValueError("npm: exit status and report disagree; scan incomplete")
    save_report("npm", data)
    return summarize("npm", counts)


def trivy_counts(data):
    results = data.get("Results")
    if not isinstance(results, list) or not results:
        raise ValueError("Trivy: no scanned targets; scan incomplete")
    counts = {key: 0 for key in ("low", "medium", "high", "critical", "unknown")}
    for target in results:
        for finding in target.get("Vulnerabilities") or []:
            severity = finding.get("Severity", "UNKNOWN").lower()
            if severity not in counts:
                severity = "unknown"
            counts[severity] += 1
    return counts


def critical_details(name, data):
    for target in data["Results"]:
        for finding in target.get("Vulnerabilities") or []:
            if finding.get("Severity") != "CRITICAL":
                continue
            values = [str(finding.get(key) or "-") for key in
                      ("VulnerabilityID", "PkgName", "InstalledVersion", "FixedVersion", "Status")]
            # Only scanner vulnerability identifiers and package metadata, never raw report or URLs.
            safe = [re.sub(r"[^a-zA-Z0-9._:+@/~-]", "?", value)[:200] for value in values]
            print(f"BLOCKER: {name} ID/package/installed/fixed/status: " + " | ".join(safe),
                  file=sys.stderr)


def trivy_scan(name, mode, target, extra):
    command = ["trivy", mode, "--scanners", "vuln", "--format", "json",
               "--list-all-pkgs", "--exit-code", "0", *extra]
    if "--input" not in extra:
        command.append(target)
    data, _ = report(command, name, ROOT, {0})
    counts = trivy_counts(data)
    if counts.get("critical", 0):
        critical_details(name, data)
    if mode == "fs":
        uv_results = [item for item in data["Results"] if item.get("Type") == "uv"]
        if not uv_results or not any(item.get("Packages") for item in uv_results):
            raise ValueError("Trivy: uv.lock packages not detected; scan incomplete")
    if mode == "image" and re.fullmatch(r"sha256:[a-f0-9]{64}", target):
        if data.get("Metadata", {}).get("ImageID") != target:
            raise ValueError("Trivy: scanned image ID differs from the requested local image")
    save_report(name, data)
    if mode == "image":
        print_review(name, data)
    return summarize(name, counts)


def python_audit():
    # Only the locked project manifests; never traverse the local .venv or .env.
    with tempfile.TemporaryDirectory(prefix="fullstack-python-audit-") as directory:
        for filename in ("uv.lock", "pyproject.toml"):
            shutil.copyfile(ROOT / "backend" / filename, Path(directory) / filename)
        return trivy_scan("python", "fs", directory, ["--include-dev-deps"])


def local_image_reference(image):
    if re.fullmatch(r"[a-f0-9]{64}", image):
        return "sha256:" + image
    return image


def main():
    try:
        mode = sys.argv[1]
        if mode == "dependencies":
            python_ok = python_audit()
            npm_ok = npm_audit()
            return int(not (python_ok and npm_ok))
        if mode in {"images", "image-archives"} and len(sys.argv) > 2:
            passed = True
            for index, image in enumerate(sys.argv[2:], 1):
                options = ["--image-src", "docker,podman"]
                if mode == "image-archives":
                    options = ["--input", image]
                if not trivy_scan(f"image-{index}", "image", local_image_reference(image), options):
                    passed = False
            return int(not passed)
        raise ValueError("usage: audit.py dependencies | images IMAGE ... | image-archives ARCHIVE ...")
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        print(f"Security gate: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
