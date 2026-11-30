import json
import os
from datetime import UTC, datetime, timedelta
from zipfile import ZipFile

from app.infrastructure.logging.request_log import JsonLines, MAX_LOG_BYTES


def test_log_rotation_at_utc_day_boundary_and_size_limit(tmp_path, capsys) -> None:
    log = JsonLines("test", tmp_path)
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
        output.truncate(MAX_LOG_BYTES)
    log.write("test_entry", "third")
    assert len(list(tmp_path.glob("app-*.zip"))) == 2
    assert json.loads(log.path.read_text())["message"] == "third"
    assert [json.loads(line)["message"] for line in capsys.readouterr().out.splitlines()] == [
        "first", "second", "third",
    ]

def test_idle_maintenance_uses_original_age(tmp_path) -> None:
    log = JsonLines("test", tmp_path)
    log.write("test_entry", "old")
    old = (datetime.now(UTC) - timedelta(days=8)).timestamp()
    os.utime(log.path, (old, old))
    log.maintain()
    assert not log.path.exists()
    assert not list(tmp_path.glob("app-*.zip"))
