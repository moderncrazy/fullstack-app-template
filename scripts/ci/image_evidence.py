"""Record actual scanned image identity and source tree after integration succeeds."""
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REVISION = re.compile(r"[0-9a-f]{40}")
IMAGE_ID = re.compile(r"sha256:[0-9a-f]{64}")


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def validate_image(service, image, revision, details):
    if not IMAGE_ID.fullmatch(image):
        raise ValueError("Invalid local image ID")
    if details["Id"] != image or details["Config"]["Labels"]["org.opencontainers.image.revision"] != revision:
        raise ValueError("Image revision or ID does not match build source: " + service)


def validate_report(service, image, report):
    if report["Metadata"]["ImageID"] != image or not report["Results"]:
        raise ValueError("Image security report does not match image: " + service)
    for target in report["Results"]:
        if any(item.get("Severity") == "CRITICAL" for item in target.get("Vulnerabilities") or []):
            raise ValueError("Critical finding in image evidence: " + service)


def image_record(service, image, revision, report_path):
    raw = subprocess.check_output(["docker", "image", "inspect", image], cwd=ROOT, text=True)
    details = json.loads(raw)[0]
    validate_image(service, image, revision, details)
    report_bytes = report_path.read_bytes()
    report = json.loads(report_bytes)
    validate_report(service, image, report)
    return {"service": service, "image_id": image, "source_commit": revision,
            "platform": details["Os"] + "/" + details["Architecture"],
            "security_report_sha256": hashlib.sha256(report_bytes).hexdigest()}


def create(backend, frontend):
    revision = git("rev-parse", "HEAD")
    if not REVISION.fullmatch(revision) or revision != os.environ["SOURCE_COMMIT"]:
        raise ValueError("Image source SHA differs from the verified checkout")
    images = []
    for index, (service, image) in enumerate((("backend", backend), ("frontend", frontend)), 1):
        path = ROOT / ".security-reports" / f"image-{index}.json"
        images.append(image_record(service, image, revision, path))
    return {"source_commit": revision, "source_tree": git("rev-parse", "HEAD^{tree}"),
            "repository": os.environ.get("GITHUB_REPOSITORY"), "run_id": os.environ.get("GITHUB_RUN_ID"),
            "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
            "images": images, "scope": "verified-local-images", "published": False}


def main():
    try:
        evidence = create(sys.argv[1], sys.argv[2])
        Path(os.environ["IMAGE_EVIDENCE_FILE"]).write_text(json.dumps(evidence, indent=2) + "\n",
                                                         encoding="utf-8")
    except (OSError, ValueError, KeyError, IndexError, TypeError, subprocess.CalledProcessError) as exc:
        print("Image evidence failed: " + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
