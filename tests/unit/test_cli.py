from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from hybridclausesearch import __version__
from hybridclausesearch.cli import _check_writable, app

runner = CliRunner()


def test_version_prints_version() -> None:
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert __version__ in result.stdout


def test_doctor_runs_and_reports_environment() -> None:
    result = runner.invoke(app, ["doctor"])
    assert result.exit_code == 0
    assert "python:" in result.stdout
    assert "hybridclausesearch" in result.stdout


def test_writability_probe_preserves_legacy_file_and_cleans_up(tmp_path: Path) -> None:
    existing = tmp_path / ".write_probe"
    existing.write_bytes(b"user data")
    assert _check_writable(tmp_path)
    assert existing.read_bytes() == b"user data"
    assert list(tmp_path.iterdir()) == [existing]
    assert not _check_writable(existing)


def test_doctor_reports_unwritable_location(tmp_path: Path, monkeypatch) -> None:
    blocked = tmp_path / "blocked"
    blocked.write_text("keep", encoding="utf-8")
    monkeypatch.setenv("HCS_DATA_DIR", str(blocked))
    monkeypatch.setenv("HCS_OUT_DIR", str(tmp_path / "out"))
    result = runner.invoke(app, ["doctor"])
    assert result.exit_code == 0
    assert "NOT writable" in result.stdout
    assert blocked.read_text(encoding="utf-8") == "keep"
