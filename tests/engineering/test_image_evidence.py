"""Validate immutable local image identity and actual scan report binding."""
import unittest

from scripts.ci.image_evidence import validate_image, validate_report


class ImageEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.image = "sha256:" + "a" * 64
        self.revision = "b" * 40
        self.details = {
            "Id": self.image,
            "Config": {"Labels": {"org.opencontainers.image.revision": self.revision}},
        }
        self.report = {"Metadata": {"ImageID": self.image}, "Results": [{"Vulnerabilities": []}]}

    def test_actual_revision_and_id_are_required(self):
        validate_image("backend", self.image, self.revision, self.details)
        with self.assertRaises(ValueError):
            validate_image("backend", self.image, "c" * 40, self.details)
        with self.assertRaises(ValueError):
            validate_image("backend", "sha256:" + "d" * 64, self.revision, self.details)

    def test_scan_report_must_match_and_have_no_critical_findings(self):
        validate_report("backend", self.image, self.report)
        with self.assertRaises(ValueError):
            validate_report("backend", "sha256:" + "d" * 64, self.report)
        self.report["Results"][0]["Vulnerabilities"] = [{"Severity": "CRITICAL"}]
        with self.assertRaises(ValueError):
            validate_report("backend", self.image, self.report)
        self.report["Results"] = []
        with self.assertRaises(ValueError):
            validate_report("backend", self.image, self.report)
