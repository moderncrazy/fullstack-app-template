import pytest
import json
import os
from datetime import UTC, datetime, timedelta
from zipfile import ZipFile

from app.core.config import Settings
from app.infrastructure.logging.request_log import JsonLines
from app.infrastructure.logging.parameters import redact


pytestmark = [pytest.mark.engineering, pytest.mark.eng_logging]


def make_log(directory) -> JsonLines:
    settings = Settings.load(environ={
        "DATABASE_URL": "postgresql://127.0.0.1:1/no_database", "TELEMETRY_ENABLED": "false",
        "LOG_DIRECTORY": str(directory),
    })
    return JsonLines(settings.app.name, settings.app.environment, settings.logging)


def test_log_rotation_at_utc_day_boundary_and_size_limit(tmp_path, capsys) -> None:
    log = make_log(tmp_path)
    log.write("test_entry", "first")
    previous_day = (datetime.now(UTC) - timedelta(days=1)).timestamp()
    os.utime(log.path, (previous_day, previous_day))
    expired = tmp_path / "app-expired.zip"
    expired.touch()
    last_week = (datetime.now(UTC) - timedelta(days=8)).timestamp()
    os.utime(expired, (last_week, last_week))

    log.write("test_entry", "second")
    archives = list(tmp_path.glob("app-*.zip"))
    assert len(archives) == 1
    assert not expired.exists()
    with ZipFile(archives[0]) as archive:
        assert json.loads(archive.read("app.log"))["message"] == "first"
    assert json.loads(log.path.read_text())["message"] == "second"

    with log.path.open("ab") as output:
        output.truncate(log.settings.max_file_size_bytes)
    log.write("test_entry", "third")
    assert len(list(tmp_path.glob("app-*.zip"))) == 2
    assert json.loads(log.path.read_text())["message"] == "third"
    assert [json.loads(line)["message"] for line in capsys.readouterr().out.splitlines()] == [
        "first", "second", "third",
    ]

def test_idle_maintenance_uses_original_age(tmp_path) -> None:
    log = make_log(tmp_path)
    log.write("test_entry", "old")
    old = (datetime.now(UTC) - timedelta(days=8)).timestamp()
    os.utime(log.path, (old, old))
    log.maintain()
    assert not log.path.exists()
    assert not list(tmp_path.glob("app-*.zip"))


def test_sensitive_value_masking_preserves_structure_and_short_value_boundaries() -> None:
    settings = Settings.load(environ={
        "CFG__LOGGING__SENSITIVE_FIELDS__PARTIAL": '["phone","email","token"]',
        "CFG__LOGGING__SENSITIVE_FIELDS__FULL": "[]",
    }).logging
    values = ["", "1", "12", "123", "1234", "12345", "123456", "1234567", "12345678", None, "测试字符甲乙丙丁"]
    source = {
        "PHONE": values,
        "nested": {"password": ["", None, "1", {"value": "private-value"}], "ordinary": "unchanged"},
        "email": {"token": "private-value", "value": "abcdefgh"},
    }
    assert redact(source, settings) == {
        "PHONE": ["", "1***", "12***", "123***", "123***4", "123***45", "123***456",
                  "123***567", "123***678", None, "测试字***乙丙丁"],
        "nested": {"password": ["", None, "***", {"value": "***"}], "ordinary": "unchanged"},
        "email": {"token": "***", "value": "abc***fgh"},
    }
