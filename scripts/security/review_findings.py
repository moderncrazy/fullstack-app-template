"""Emit bounded scanner metadata for review, not raw reports or credentials."""
import re


def safe_value(value):
    return re.sub(r"[^a-zA-Z0-9._:+@/~-]", "?", str(value or "-"))[:200]


def review_rows(data):
    rows = set()
    for target in data["Results"]:
        for finding in target.get("Vulnerabilities") or []:
            severity = str(finding.get("Severity", "UNKNOWN")).upper()
            if severity in {"LOW", "MEDIUM", "CRITICAL"}:
                continue
            fields = [safe_value(finding.get(key)) for key in
                      ("VulnerabilityID", "PkgName", "InstalledVersion", "FixedVersion", "Status")]
            fields.extend((safe_value(severity), safe_value(target.get("Type"))))
            rows.add(tuple(fields))
    return sorted(rows)


def print_review(name, data):
    for row in review_rows(data):
        print("REVIEW " + name + " | " + " | ".join(row), flush=True)
