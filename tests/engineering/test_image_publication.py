"""Verify when the shared GitLab image command may publish."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.checks.toolchain import docker_versions

ROOT = Path(__file__).resolve().parents[2]
SHA = "a" * 40
FAKE = r"""#!/bin/sh
set -eu
test -z "${LOOPFORGE_HARBOR_ROBOT_TOKEN+x}${HARBOR_ROBOT_TOKEN+x}"
printf '%s\n' "${0##*/} $*" >> "$COMMAND_LOG"
case "${0##*/}" in
    buildctl-daemonless.sh)
        case " $* " in
            *" filename=backend/Dockerfile "*) exit "${BACKEND_BUILD_EXIT:-0}" ;;
        esac
        ;;
    python3) exit "${SCAN_EXIT:-0}" ;;
    skopeo)
        if [ "$1" = login ]; then
            read -r credential
            test "$credential" = fixture-only
        else
            while [ "$1" != --digestfile ]; do shift; done
            printf 'fixture-digest\n' > "$2"
        fi
        ;;
esac
"""


class ImagePublicationTests(unittest.TestCase):
    def run_pipeline(self, source, protected="false", *, credentials=False, scan_exit=0, build_exit=0, warm_cache=False):
        with tempfile.TemporaryDirectory() as temp:
            workspace = Path(temp)
            for name in ("buildctl-daemonless.sh", "python3", "skopeo"):
                command = workspace / name
                command.write_text(FAKE)
                command.chmod(0o700)
            if warm_cache:
                frontend = workspace / ".buildkit-cache" / "frontend"
                frontend.mkdir(parents=True)
                (frontend / "index.json").write_text("{}")
            log = workspace / "commands.log"
            env = {
                "PATH": str(workspace) + os.pathsep + os.defpath,
                "COMMAND_LOG": str(log), "SCAN_EXIT": str(scan_exit),
                "BACKEND_BUILD_EXIT": str(build_exit),
                "CI_PIPELINE_SOURCE": source, "CI_COMMIT_REF_PROTECTED": protected,
                "CI_COMMIT_SHA": SHA, "CI_COMMIT_BRANCH": "dev",
                "TMPDIR": str(workspace), "CI_PROJECT_DIR": str(workspace), "CI_PROJECT_ID": "11",
                "CI_PROJECT_PATH_SLUG": "templates-fullstack-app-template",
                "HARBOR_REGISTRY": "registry.example.invalid",
                "HARBOR_PROJECT": "loopforge-project", "HARBOR_ROBOT_TOKEN": "old-fixture",
            }
            if credentials:
                env.update(LOOPFORGE_HARBOR_ROBOT_USER="fixture-user",
                           LOOPFORGE_HARBOR_ROBOT_TOKEN="fixture-only")
            result = subprocess.run(
                ["sh", str(ROOT / "scripts/ci/build-and-push.sh")],
                cwd=workspace, env=env, capture_output=True, text=True, check=False,
            )
            commands = []
            if log.exists():
                commands = log.read_text().splitlines()
            return result, commands

    def test_merge_request_and_web_only_build_and_scan(self):
        for source in ("merge_request_event", "web"):
            with self.subTest(source=source):
                result, commands = self.run_pipeline(source)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual([line.split()[0] for line in commands],
                                 ["buildctl-daemonless.sh", "buildctl-daemonless.sh", "python3"])

    def test_protected_push_scans_before_publishing_current_commit(self):
        result, commands = self.run_pipeline("push", "true", credentials=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(commands), 6)
        self.assertIn("image-layouts", commands[2])
        self.assertTrue(commands[3].startswith("skopeo login "))
        for service, command in zip(("frontend", "backend"), commands[4:], strict=True):
            self.assertTrue(command.endswith("registry.example.invalid/loopforge-project/"
                                             f"templates-fullstack-app-template-11-{service}:{SHA}"))

    def test_unprotected_push_and_failed_scan_do_not_publish(self):
        result, commands = self.run_pipeline("push", credentials=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(commands, [])
        result, commands = self.run_pipeline("push", "true", credentials=True, scan_exit=1)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(len(commands), 3)
        self.assertFalse(any(line.startswith("skopeo ") for line in commands))

    def test_only_the_warm_service_imports_its_cache(self):
        result, commands = self.run_pipeline("merge_request_event", warm_cache=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        frontend = next(line for line in commands if "filename=frontend/Dockerfile" in line)
        backend = next(line for line in commands if "filename=backend/Dockerfile" in line)
        self.assertIn("--import-cache type=local,src=", frontend)
        self.assertNotIn("--import-cache", backend)
        self.assertIn("--export-cache type=local,dest=", frontend)
        self.assertIn("--export-cache type=local,dest=", backend)

    def test_one_failed_build_blocks_scanning_and_publication(self):
        result, commands = self.run_pipeline("push", "true", credentials=True, build_exit=1)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual([line.split()[0] for line in commands],
                         ["buildctl-daemonless.sh", "buildctl-daemonless.sh"])

class DockerfileVersionsTests(unittest.TestCase):
    def test_daocloud_retains_exact_version_checks(self):
        references = (
            ("node", "docker.m.daocloud.io/library/node", "24-trixie-slim"),
            ("python", "docker.m.daocloud.io/library/python", "3.12-slim"),
            ("ghcr.io/astral-sh/uv", "ghcr.m.daocloud.io/astral-sh/uv", "0.12.2"),
        )
        for image, mirror, version in references:
            with self.subTest(image=image):
                self.assertEqual(docker_versions(f"FROM {mirror}:{version} AS build", image), [version])
                self.assertEqual(docker_versions(f"FROM unknown.invalid/{image}:{version}", image), [])
