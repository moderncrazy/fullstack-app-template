"""Current CI must bind image evidence to both scan reports."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.ci.verified_images import reconcile_images


class VerifiedImagesTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.head = "a" * 40
        self.tree = "b" * 40
        self.evidence = {"source_commit": self.head, "source_tree": self.tree,
                         "repository": "owner/project", "run_id": "42", "run_attempt": "1",
                         "scope": "verified-local-images", "published": False, "images": []}
        for index, service in enumerate(("backend", "frontend"), 1):
            image = "sha256:" + str(index) * 64
            report = json.dumps({"Metadata": {"ImageID": image}, "Results": [{"Vulnerabilities": []}]}).encode()
            (self.root / f"image-{index}.json").write_bytes(report)
            self.evidence["images"].append({"service": service, "image_id": image,
                                            "source_commit": self.head,
                                            "security_report_sha256": hashlib.sha256(report).hexdigest()})

    def verify(self):
        return reconcile_images(self.evidence, self.root, self.head, self.tree, "owner/project", "42")

    def test_current_run_evidence(self):
        self.assertEqual(self.verify(), self.evidence)
        self.evidence["run_id"] = "41"
        with self.assertRaises(ValueError):
            self.verify()

    def test_report_tamper_is_rejected(self):
        self.assertEqual(self.verify()["source_tree"], self.tree)
        (self.root / "image-1.json").write_text("{}")
        with self.assertRaises(ValueError):
            self.verify()
