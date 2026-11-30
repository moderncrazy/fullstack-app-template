import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class InitConfiguration(unittest.TestCase):
    def test_init_preserves_existing_local_config(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "scripts/setup").mkdir(parents=True)
            shutil.copyfile(ROOT / "scripts/setup/init-config.sh", root / "scripts/setup/init-config.sh")
            for name in (".", "backend", "frontend"):
                target = root / name
                target.mkdir(exist_ok=True)
                (target / ".env.example").write_text("KEY=example\n")
            (root / "backend/.env").write_text("KEY=existing\n")
            for attempt in range(2):
                subprocess.run(["sh", "scripts/setup/init-config.sh"], cwd=root, check=True)
            self.assertEqual((root / ".env").read_text(), "KEY=example\n")
            self.assertEqual((root / "frontend/.env").read_text(), "KEY=example\n")
            self.assertEqual((root / "backend/.env").read_text(), "KEY=existing\n")
