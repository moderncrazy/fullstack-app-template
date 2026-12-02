"""Reconcile current-run image evidence with exact scan artifacts."""
import hashlib
import json
import re

from scripts.ci.image_evidence import IMAGE_ID, validate_report

SERVICES = ("backend", "frontend")


def validate_identity(evidence, head, tree, repository, run_id):
    expected = {"source_commit": head, "source_tree": tree,
                "repository": repository, "run_id": run_id,
                "scope": "verified-local-images", "published": False}
    for key, value in expected.items():
        if evidence.get(key) != value:
            raise ValueError("Image evidence mismatch: " + key)
    if not re.fullmatch(r"[1-9]\d*", str(evidence.get("run_attempt"))):
        raise ValueError("Missing image evidence run attempt")
    if [entry.get("service") for entry in evidence["images"]] != list(SERVICES):
        raise ValueError("Missing or unexpected image evidence service")


def verify_image_records(evidence, directory, head):
    for index, entry in enumerate(evidence["images"], 1):
        image = entry["image_id"]
        service = entry["service"]
        if not IMAGE_ID.fullmatch(image) or entry.get("source_commit") != head:
            raise ValueError("Image record source or ID differs: " + service)
        report = (directory / f"image-{index}.json").read_bytes()
        if hashlib.sha256(report).hexdigest() != entry.get("security_report_sha256"):
            raise ValueError("Image scan report digest differs: " + service)
        validate_report(service, image, json.loads(report))


def reconcile_images(evidence, directory, head, tree, repository, run_id):
    validate_identity(evidence, head, tree, repository, run_id)
    verify_image_records(evidence, directory, head)
    return evidence
