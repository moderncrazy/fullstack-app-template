import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from app.core.config import Settings

if __name__ == "__main__":
    Settings.load(environ={}, dotenv_path=ROOT / "backend/.env.example")
    print("Backend example configuration is valid")
