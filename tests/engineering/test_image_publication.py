"""Verify when the shared GitLab image command may publish."""
import os
import socket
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
    buildctl|buildctl-daemonless.sh)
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
    def run_pipeline(self, source, protected="false", *, service="frontend", publish="no",
                     credentials=False, scan_exit=0, build_exit=0, warm_cache=False, shared=False):
        with tempfile.TemporaryDirectory() as temp:
            workspace = Path(temp)
            for name in ("buildctl", "buildctl-daemonless.sh", "python3", "skopeo"):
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
                "HARBOR_ROBOT_TOKEN": "old-fixture",
            }
            if credentials:
                host = "registry.example.invalid"
                if source == "push":
                    host = "https://registry.example.invalid/"
                env.update(LOOPFORGE_HARBOR_ROBOT_HOST=host,
                           LOOPFORGE_HARBOR_ROBOT_USER="fixture-user",
                           LOOPFORGE_HARBOR_ROBOT_TOKEN="fixture-only")
            socket_path = workspace / "buildkit.sock"
            env["BUILDKIT_SOCKET"] = str(socket_path)
            with socket.socket(socket.AF_UNIX) as listener:
                if shared:
                    listener.bind(str(socket_path))
                result = subprocess.run(
                    ["sh", str(ROOT / "scripts/ci/build-and-push.sh"), service, publish],
                    cwd=workspace, env=env, capture_output=True, text=True, check=False,
                )
            commands = []
            if log.exists():
                commands = log.read_text().splitlines()
            return result, commands

    def test_merge_request_and_manual_ci_default_to_build_and_scan(self):
        for source, publish in (("merge_request_event", "yes"), ("web", "no"), ("api", "no")):
            with self.subTest(source=source):
                result, commands = self.run_pipeline(source, publish=publish)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual([line.split()[0] for line in commands], ["buildctl-daemonless.sh", "python3"])
                self.assertIn("filename=frontend/Dockerfile", commands[0])
                self.assertTrue(commands[1].endswith("/frontend"))

    def test_protected_publish_scans_selected_service_before_pushing_current_commit(self):
        for source, service in (("push", "frontend"), ("web", "backend"), ("api", "backend")):
            with self.subTest(source=source, service=service):
                result, commands = self.run_pipeline(source, "true", credentials=True, service=service, publish="yes",
                                                     shared=source == "push")
                self.assertEqual(result.returncode, 0, result.stderr)
                build, scan, login, push = commands
                self.assertIn(f"filename={service}/Dockerfile", build)
                self.assertIn("image-layouts", scan)
                self.assertTrue(scan.endswith(f"/{service}"))
                self.assertTrue(login.startswith("skopeo login "))
                self.assertTrue(login.endswith("registry.example.invalid"))
                self.assertTrue(push.endswith("registry.example.invalid/loopforge-project/"
                                              f"templates-fullstack-app-template-11-{service}:{SHA}"))

    def test_unprotected_publish_and_failed_scan_do_not_push(self):
        for source in ("push", "web", "api"):
            with self.subTest(source=source):
                result, commands = self.run_pipeline(source, credentials=True, publish="yes")
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(commands, [])
        result, commands = self.run_pipeline("push", "true", credentials=True, scan_exit=1)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual([line.split()[0] for line in commands], ["buildctl-daemonless.sh", "python3"])

    def test_only_the_selected_service_imports_its_cache(self):
        for service in ("frontend", "backend"):
            with self.subTest(service=service):
                result, commands = self.run_pipeline("merge_request_event", service=service, warm_cache=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("--export-cache type=local,dest=", commands[0])
                if service == "frontend":
                    self.assertIn("--import-cache type=local,src=", commands[0])
                else:
                    self.assertNotIn("--import-cache", commands[0])

    def test_shared_worker_builds_and_scans_each_service_without_local_cache(self):
        for service in ("frontend", "backend"):
            with self.subTest(service=service):
                result, commands = self.run_pipeline("merge_request_event", service=service,
                                                     shared=True, warm_cache=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                build, scan = commands
                self.assertTrue(build.startswith("buildctl --addr unix://"))
                self.assertIn("buildkit.sock build ", build)
                self.assertIn(f"filename={service}/Dockerfile", build)
                self.assertIn(f"build-arg:SOURCE_COMMIT={SHA}", build)
                self.assertNotIn("--import-cache", build)
                self.assertNotIn("--export-cache", build)
                self.assertTrue(scan.endswith(f"/{service}"))

    def test_failed_shared_build_does_not_fall_back_or_publish(self):
        result, commands = self.run_pipeline("push", "true", credentials=True, service="backend",
                                             build_exit=1, shared=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual([line.split()[0] for line in commands], ["buildctl"])

    def test_failed_build_blocks_scanning_and_publication(self):
        result, commands = self.run_pipeline("push", "true", credentials=True, service="backend", build_exit=1)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual([line.split()[0] for line in commands], ["buildctl-daemonless.sh"])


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
