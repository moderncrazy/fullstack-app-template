"""Representative positive/negative cases for long-lived engineering policy."""
import copy
import json
import tempfile
import unittest
from pathlib import Path

import yaml

from scripts.checks import engineering as policy

ROOT = Path(__file__).resolve().parents[2]


class EngineeringPolicyTests(unittest.TestCase):
    def test_current_static_declarations(self):
        self.assertEqual(policy.check(ROOT, {}), [])

    def test_docker_base_lock_user(self):
        source = (ROOT / "backend/Dockerfile").read_text()
        for old, new, code in (
            ("python:3.12-slim", "python:latest", "ENG003"),
            ("uv sync --locked", "uv sync", "ENG004"),
            ("USER 10001:10001", "USER root", "ENG005"),
        ):
            with self.subTest(code=code):
                errors = policy.docker_errors("backend", source.replace(old, new))
                self.assertTrue(any(error.startswith(code) for error in errors))
        self.assertTrue(policy.pinned_image("registry.example:5000/team/app:1.2.3"))
        self.assertFalse(policy.pinned_image("registry.example:5000/team/app"))
        self.assertFalse(policy.pinned_image("app:latest"))
        self.assertFalse(policy.pinned_image("app:stable"))

    def test_compose_security_persistence_isolation(self):
        compose = yaml.safe_load((ROOT / "compose.yaml").read_text())
        isolated = yaml.safe_load((ROOT / "tests/e2e/compose.yaml").read_text())
        cases = (
            ("ENG006", "privileged"),
            ("ENG006", "socket"),
            ("ENG007", "health"),
            ("ENG008", "storage"),
            ("ENG009", "isolation"),
        )
        for code, case in cases:
            with self.subTest(code=code, case=case):
                current, override = copy.deepcopy(compose), copy.deepcopy(isolated)
                if case == "privileged":
                    current["services"]["backend"]["privileged"] = True
                elif case == "socket":
                    current["services"]["backend"]["volumes"].append("/var/run/docker.sock:/var/run/docker.sock:ro")
                elif case == "health":
                    current["services"]["frontend"].pop("healthcheck")
                elif case == "storage":
                    current["services"]["db"]["volumes"][0].update(source="pgdata", type="volume")
                elif case == "isolation":
                    override["services"]["backend"].pop("volumes")
                else:
                    self.fail("unknown fixture case")
                self.assertTrue(any(error.startswith(code) for error in policy.compose_errors(current, override)))

    def test_semver(self):
        self.assertEqual(policy.version_errors("0.1.0", "1.2.3-rc.1+build.5"), [])
        for value in ("1.2", "01.2.3", "1.2.3-01", "v1.2.3", None):
            self.assertTrue(policy.version_errors(value, "1.0.0"))

    def test_actual_direction_not_description(self):
        for base, head in (("dev", "feat/example"), ("test", "dev"), ("uat", "test"), ("main", "uat")):
            self.assertEqual(policy.direction_errors(base, head, True), [])
        for base, head, same in (("main", "dev", True), ("uat", "release/x", True),
                                 ("test", "dev", False), ("dev", "main", True)):
            self.assertTrue(policy.direction_errors(base, head, same))

    def test_iteration_only_targets_dev_in_same_repository(self):
        branch = "iteration/blog-v1"
        self.assertEqual(policy.direction_errors("dev", branch, True), [])
        self.assertTrue(policy.direction_errors("dev", branch, False))
        self.assertTrue(policy.direction_errors("dev", "iteration/blog/v1", True))
        self.assertTrue(policy.direction_errors(branch, "feat/post", True))
        for target in ("test", "uat", "main"):
            self.assertTrue(policy.direction_errors(target, branch, True))

    def test_event_reads_actual_refs(self):
        event = {"pull_request": {
            "base": {"ref": "main", "repo": {"full_name": "owner/project"}},
            "head": {"ref": "dev", "repo": {"full_name": "owner/project"}},
            "body": "approved", "labels": [{"name": "approved"}],
        }}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "event.json"
            path.write_text(json.dumps(event))
            environment = {"GITHUB_EVENT_NAME": "pull_request", "GITHUB_EVENT_PATH": str(path)}
            self.assertTrue(policy.event_errors(environment))
            event["pull_request"]["head"]["ref"] = "uat"
            path.write_text(json.dumps(event))
            self.assertEqual(policy.event_errors(environment), [])

    def test_ci_must_not_skip_required_gate(self):
        workflow = yaml.safe_load((ROOT / ".github/workflows/verify.yml").read_text())
        triggers = workflow.get("on", workflow.get(True))
        triggers["pull_request"]["paths-ignore"] = ["**"]
        self.assertTrue(policy.workflow_errors(workflow))
        triggers["pull_request"].pop("paths-ignore")
        step = next(step for step in workflow["jobs"]["integration"]["steps"] if step.get("run") == "python3 -m scripts.ci.execute integration")
        step["continue-on-error"] = True
        self.assertTrue(policy.workflow_errors(workflow))

    def test_gitlab_direction_requires_same_project(self):
        environment = {
            "GITLAB_CI": "true", "CI_PIPELINE_SOURCE": "merge_request_event",
            "CI_MERGE_REQUEST_SOURCE_PROJECT_ID": "10",
            "CI_MERGE_REQUEST_PROJECT_ID": "10",
            "CI_MERGE_REQUEST_SOURCE_BRANCH_NAME": "test",
            "CI_MERGE_REQUEST_TARGET_BRANCH_NAME": "uat",
        }
        self.assertEqual(policy.event_errors(environment), [])
        environment["CI_MERGE_REQUEST_SOURCE_PROJECT_ID"] = "11"
        self.assertTrue(policy.event_errors(environment))
        environment["CI_MERGE_REQUEST_SOURCE_PROJECT_ID"] = "10"
        del environment["CI_MERGE_REQUEST_PROJECT_ID"]
        self.assertTrue(policy.event_errors(environment))

    def test_aggregate_must_include_all_jobs(self):
        workflow = yaml.safe_load((ROOT / ".github/workflows/verify.yml").read_text())
        workflow["jobs"]["verify"]["needs"].remove("security")
        self.assertTrue(policy.workflow_errors(workflow))
