"""Public pool configuration, lifecycle and explicit transaction regression tests."""
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.config import Settings
from app.infrastructure.config.models import DatabaseSettings
from app.main import create_app


def test_pool_configuration_has_valid_bounds():
    settings = Settings.load(environ={"TELEMETRY_ENABLED": "false"}).database
    assert 0 <= settings.pool_min_size <= settings.pool_max_size
    assert settings.pool_max_size > 0
    assert settings.pool_timeout_seconds > 0
    values = settings.model_dump()
    values.update(pool_min_size=6, pool_max_size=5)
    with pytest.raises(ValidationError):
        DatabaseSettings.model_validate(values)


def test_pool_creation_is_deferred_and_configured():
    from app.infrastructure.database.pool import create_pool

    settings = Settings.load(environ={"TELEMETRY_ENABLED": "false"}).database
    with patch("app.infrastructure.database.pool.ConnectionPool") as constructor:
        pool = create_pool(settings)
    assert pool is constructor.return_value
    assert constructor.call_args.kwargs["open"] is False
    assert constructor.call_args.kwargs["min_size"] == settings.pool_min_size
    assert constructor.call_args.kwargs["max_size"] == settings.pool_max_size
    assert constructor.call_args.kwargs["timeout"] == settings.pool_timeout_seconds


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


def test_transaction_yields_one_connection_and_returns_it():
    from app.infrastructure.database import transaction

    pool = MagicMock()
    conn = pool.connection.return_value.__enter__.return_value
    boundary = conn.transaction.return_value
    with transaction(pool) as acquired:
        assert acquired is conn
    pool.connection.assert_called_once()
    boundary.__enter__.assert_called_once()
    boundary.__exit__.assert_called_once_with(None, None, None)
    pool.connection.return_value.__exit__.assert_called_once_with(None, None, None)


def test_transaction_does_not_swallow_failures():
    from app.infrastructure.database import transaction

    pool = MagicMock()
    checkout = pool.connection.return_value
    checkout.__exit__.return_value = False
    conn = checkout.__enter__.return_value
    boundary = conn.transaction.return_value
    boundary.__exit__.return_value = False
    with pytest.raises(ValueError, match="rollback fixture"):
        with transaction(pool):
            raise ValueError("rollback fixture")
    assert boundary.__exit__.call_args.args[0] is ValueError
    assert checkout.__exit__.call_args.args[0] is ValueError
