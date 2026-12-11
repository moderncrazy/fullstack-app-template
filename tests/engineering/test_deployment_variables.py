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
                "HARBOR_REGISTRY": "registry.example.invalid",
                "HARBOR_PROJECT": "applications",
                "LOOPFORGE_KUBECONFIG": str(kubeconfig),
                "LOOPFORGE_KUBE_NAMESPACE": "legacy-namespace",
                "LOOPFORGE_KUBE_CONTEXT": "legacy-context",
                "LOOPFORGE_HELM_VALUES": str(kubeconfig),
            }
            for environment in BRANCHES:
                env[f"LOOPFORGE_KUBE_{environment.upper()}_NAMESPACE"] = f"{environment}-apps"
                env[f"LOOPFORGE_KUBE_{environment.upper()}_CONTEXT"] = f"{environment}-context"
                for app in ("frontend", "backend"):
                    values = root / f"{environment}-{app}.yaml"
                    values.write_text("fixture: true")
                    env[f"LOOPFORGE_HELM_11_{environment.upper()}_{app.upper()}_VALUES"] = str(values)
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

    def test_stages_use_their_own_namespace_context_and_values(self):
        for stage in BRANCHES:
            for service in ("frontend", "backend"):
                with self.subTest(stage=stage, service=service):
                    result, commands = self.deploy(stage, service)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual([args[0] for args in commands], ["pull", "template", "upgrade"])
                    upgrade = commands[-1]
                    self.assertIn(f"lf-11-{stage}-{service}", upgrade)
                    self.assertEqual(upgrade[upgrade.index("--namespace") + 1], f"{stage}-apps")
                    self.assertEqual(upgrade[upgrade.index("--kube-context") + 1], f"{stage}-context")
                    self.assertEqual(Path(upgrade[upgrade.index("--values") + 1]).name, f"{stage}-{service}.yaml")

    def test_missing_target_configuration_cannot_use_legacy_values(self):
        for key in ("LOOPFORGE_KUBE_TEST_NAMESPACE", "LOOPFORGE_KUBE_TEST_CONTEXT",
                    "LOOPFORGE_HELM_11_TEST_BACKEND_VALUES"):
            with self.subTest(key=key):
                result, commands = self.deploy("test", "backend", missing=key)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(key, result.stderr)
                self.assertEqual(commands, [])

    def test_dev_branch_cannot_deploy_test(self):
        result, commands = self.deploy("test", "backend", branch="dev")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(commands, [])
