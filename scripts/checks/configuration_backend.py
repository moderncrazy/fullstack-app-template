import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from app.core.config import Settings, read_yaml
from app.core.config_declarations import ConfigurationError, render_example


def main() -> None:
    yaml_path = ROOT / "backend/config/application.yaml"
    example_path = ROOT / "backend/.env.example"
    expected = render_example(read_yaml(yaml_path))
    if sys.argv[1:] == ["--generate"]:
        example_path.write_text(expected, encoding="utf-8")
        return
    if example_path.read_text(encoding="utf-8") != expected:
        raise ConfigurationError("CFG010: backend .env.example differs; run make config-generate")
    Settings.load(environ={})
    Settings.load(environ={}, dotenv_path=example_path)
    print("Backend example configuration is valid")


if __name__ == "__main__":
    main()
