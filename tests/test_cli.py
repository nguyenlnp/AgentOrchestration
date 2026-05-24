import argparse

import pytest

from src.cli.main import cli, non_negative_int


def test_non_negative_int_accepts_zero():
    assert non_negative_int("0") == 0


def test_non_negative_int_rejects_negative_values():
    with pytest.raises(argparse.ArgumentTypeError):
        non_negative_int("-5")


def test_logs_tail_rejects_negative_values(monkeypatch):
    monkeypatch.setattr("sys.argv", ["agent-orchestrator", "logs", "agent-1", "--tail", "-5"])

    with pytest.raises(SystemExit) as exc_info:
        cli()

    assert exc_info.value.code == 2
