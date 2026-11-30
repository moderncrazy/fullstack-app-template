import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from app.core.config import Settings, read_yaml
from app.core.config_declarations import ConfigurationError, render_example, validation_environment


def main() -> None:
    yaml_path = ROOT / "backend/config/application.yaml"
    example_path = ROOT / "backend/.env.example"
    data = read_yaml(yaml_path)
    expected = render_example(data)
    if sys.argv[1:] == ["--generate"]:
        example_path.write_text(expected, encoding="utf-8")
        return
    if example_path.read_text(encoding="utf-8") != expected:
        raise ConfigurationError("CFG010: backend .env.example differs; run make config-generate")
    fixture_path = ROOT / "backend/tests/fixtures/configuration.json"
    fixture: object = {}
    if fixture_path.exists():
        try:
            fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raise ConfigurationError("invalid configuration validation fixture") from None
    environment = validation_environment(data, fixture)
    Settings.load(environ=environment)
    Settings.load(environ=environment, dotenv_path=example_path)
    print("Backend example configuration is valid")


if __name__ == "__main__":
    main()
