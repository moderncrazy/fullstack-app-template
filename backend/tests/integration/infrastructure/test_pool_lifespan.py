"""Application lifespan integration with an isolated pool boundary."""
import pytest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


pytestmark = [pytest.mark.engineering, pytest.mark.eng_database]


def test_app_lifespan_opens_and_closes_one_pool(tmp_path):
    settings = Settings.load(environ={"TELEMETRY_ENABLED": "false", "LOG_DIRECTORY": str(tmp_path)})
    with patch("app.main.create_pool") as factory:
        pool = factory.return_value
        app = create_app(settings)
        with TestClient(app) as client:
            assert client.get("/health").status_code == 200
            pool.open.assert_called_once()
            pool.close.assert_not_called()
        pool.close.assert_called_once()
        factory.assert_called_once_with(settings.database)
