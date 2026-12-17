"""Exercise both build routes without making network requests."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
BUILD = r"""
set -eu
. tests/e2e/build.sh
engine=docker
project=fixture
SOURCE_COMMIT=unknown
CI_BUILD_CACHE_DIR=$RUNNER_TEMP/buildkit-cache
compose() { echo "$@" > "$RUNNER_TEMP/compose"; }
docker() {
    if [ "$1" = image ]; then return; fi
    while [ "$#" -gt 0 ]; do
        case "$1" in
            --file) file=$2 ;;
            --tag) tag=$2 ;;
            --cache-to) mkdir -p "$(echo "$2" | cut -d, -f2 | cut -d= -f2)" ;;
        esac
        shift
    done
    cp "$file" "$RUNNER_TEMP/$tag"
}
build_runtime_images
"""


class GithubBaseImages(unittest.TestCase):
    def build(self, github):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        env = dict(os.environ, GITHUB_ACTIONS=github, RUNNER_TEMP=directory.name)
        subprocess.run(["sh", "-c", BUILD], cwd=ROOT, env=env, check=True)
        return Path(directory.name)

    def test_github_only_changes_from_hosts(self):
        root = self.build("true")
        for service in ("backend", "frontend"):
            source = (ROOT / service / "Dockerfile").read_text()
            expected = source.replace("FROM docker.m.daocloud.io/", "FROM docker.io/")
            expected = expected.replace("FROM ghcr.m.daocloud.io/", "FROM ghcr.io/")
            actual = (root / ("fixture-" + service)).read_text()
            self.assertEqual(expected, actual)
            self.assertNotIn(".daocloud.io/", actual)

    def test_non_github_keeps_compose(self):
        root = self.build("false")
        self.assertEqual("build\n", (root / "compose").read_text())
        self.assertFalse((root / "buildkit-cache").exists())
