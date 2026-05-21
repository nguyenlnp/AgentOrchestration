import pytest

from src.cli.main import cli, non_negative_int


def test_logs_rejects_negative_tail(monkeypatch):
    monkeypatch.setattr("sys.argv", ["ao", "logs", "agent-1", "--tail", "-5"])

    with pytest.raises(SystemExit) as exc_info:
        cli()

    assert exc_info.value.code == 2


def test_non_negative_int_accepts_zero_and_positive_values():
    assert non_negative_int("0") == 0
    assert non_negative_int("25") == 25


def test_non_negative_int_rejects_negative_values():
    with pytest.raises(Exception, match="non-negative"):
        non_negative_int("-1")