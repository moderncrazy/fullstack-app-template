"""Verify target selection through the GitLab Helm deployment entry point."""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIGEST = "sha256:" + "a" * 64
BRANCHES = {"dev": "dev", "test": "test", "uat": "uat", "production": "main"}
HELM = """#!/usr/bin/env python3
import json
import os
import sys

args = sys.argv[1:]
with open(os.environ["HELM_CALLS"], "a") as log:
    log.write(json.dumps(args) + "\\n")
if args[0] == "template":
    repository = next(arg.split("=", 1)[1] for arg in args if arg.startswith("image.repository="))
    digest = next(arg.split("=", 1)[1] for arg in args if arg.startswith("image.digest="))
    print(f"image: {repository}@{digest}")
"""


class DeploymentVariablesTests(unittest.TestCase):
    def deploy(self, stage, service, *, missing=None, branch=None):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            helm = root / "helm"
            helm.write_text(HELM)
            helm.chmod(0o700)
            kubeconfig = root / "kubeconfig"
            kubeconfig.write_text("fixture")
            calls = root / "helm.jsonl"
            env = {
                "PATH": f"{root}{os.pathsep}{os.environ['PATH']}",
                "HELM_CALLS": str(calls),
                "CI_PROJECT_ID": "11",
                "CI_PROJECT_PATH_SLUG": "templates-fullstack",
                "CI_PIPELINE_SOURCE": "web",
                "CI_COMMIT_REF_PROTECTED": "true",
                "CI_COMMIT_BRANCH": branch or BRANCHES[stage],
                "LOOPFORGE_HARBOR_ROBOT_HOST": "registry.example.invalid",
                "LOOPFORGE_KUBECONFIG": str(kubeconfig),
                "LOOPFORGE_KUBE_NAMESPACE": "legacy-namespace",
                "LOOPFORGE_KUBE_CONTEXT": "instance-context",
                "LOOPFORGE_HELM_VALUES": str(root / f"{stage}-{service}.yaml"),
            }
            for environment in BRANCHES:
                env[f"LOOPFORGE_KUBE_{environment.upper()}_NAMESPACE"] = f"{environment}-apps"
                for app in ("frontend", "backend"):
                    values = root / f"{environment}-{app}.yaml"
                    values.write_text("fixture: true")
            if stage == "test":
                env["LOOPFORGE_HARBOR_ROBOT_HOST"] = "https://registry.example.invalid/"
            if missing:
                del env[missing]
            result = subprocess.run(
                ["sh", str(ROOT / "scripts/ci/deploy-helm.sh"), service, stage,
                 service, "1.0.0", DIGEST, DIGEST],
                env=env, capture_output=True, text=True, check=False,
            )
            commands = []
            if calls.exists():
                commands = [json.loads(line) for line in calls.read_text().splitlines()]
            return result, commands

    def test_stages_use_their_namespace_and_project_values_with_instance_context(self):
        for stage in BRANCHES:
            for service in ("frontend", "backend"):
                with self.subTest(stage=stage, service=service):
                    result, commands = self.deploy(stage, service)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual([args[0] for args in commands], ["pull", "template", "upgrade"])
                    upgrade = commands[-1]
                    self.assertEqual(commands[0][1], "oci://registry.example.invalid/gitlab-ci/common-service")
                    self.assertIn(f"image.repository=registry.example.invalid/loopforge-project/"
                                  f"templates-fullstack-11-{service}", upgrade)
                    self.assertIn(f"lf-11-{stage}-{service}", upgrade)
                    self.assertEqual(upgrade[upgrade.index("--namespace") + 1], f"{stage}-apps")
                    self.assertEqual(upgrade[upgrade.index("--kube-context") + 1], "instance-context")
                    self.assertEqual(Path(upgrade[upgrade.index("--values") + 1]).name, f"{stage}-{service}.yaml")

    def test_missing_target_configuration_cannot_use_legacy_values(self):
        for key in ("LOOPFORGE_KUBE_TEST_NAMESPACE", "LOOPFORGE_KUBE_CONTEXT",
                    "LOOPFORGE_HELM_VALUES", "LOOPFORGE_HARBOR_ROBOT_HOST"):
            with self.subTest(key=key):
                result, commands = self.deploy("test", "backend", missing=key)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(key, result.stderr)
                self.assertEqual(commands, [])

    def test_dev_branch_cannot_deploy_test(self):
        result, commands = self.deploy("test", "backend", branch="dev")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(commands, [])

    def test_template_initializes_isolated_service_values(self):
        manifest = json.loads((ROOT / ".template.json").read_text(encoding="utf-8"))
        self.assertIs(manifest["bootstrapDeploy"], True)
        self.assertCountEqual(manifest["services"], ["frontend", "backend"])
        self.assertCountEqual(manifest["environments"], ["dev", "test"])
        values = manifest["helmValues"]
        self.assertEqual(set(values), {"dev/frontend", "dev/backend", "test/frontend", "test/backend"})
        for stage, app_env in (("dev", "development"), ("test", "test")):
            for service, port, uid in (("frontend", 3000, 1000), ("backend", 8000, 10001)):
                with self.subTest(stage=stage, service=service):
                    raw = json.dumps(values[f"{stage}/{service}"])
                    config = json.loads(raw.replace("${GITLAB_PROJECT_ID}", "42"))
                    self.assertEqual(config["containerPort"], port)
                    self.assertEqual(config["service"]["port"], port)
                    self.assertEqual(config["securityContext"]["runAsUser"], uid)
                    for probe, path in (("livenessProbe", "/health"), ("readinessProbe", "/ready")):
                        self.assertEqual(config[probe]["httpGet"], {"path": path, "port": port})
                    expected = {"APP_ENV": app_env}
                    if service == "frontend":
                        expected["BACKEND_URL"] = f"http://lf-42-{stage}-backend:8000"
                    self.assertEqual(config["configMap"], {"enabled": True, "data": expected})
