from pathlib import Path

import pytest

from src.agent.sandbox import AgentSandbox


def test_safe_child_path_returns_path_inside_sandbox(tmp_path):
    sandbox = AgentSandbox(base_path=str(tmp_path))
    root = sandbox.create("agent-1")

    child = sandbox.safe_child_path("agent-1", "logs/output.txt")

    assert child == root.resolve() / "logs" / "output.txt"


def test_safe_child_path_rejects_parent_traversal(tmp_path):
    sandbox = AgentSandbox(base_path=str(tmp_path))
    sandbox.create("agent-1")

    with pytest.raises(ValueError, match="escapes"):
        sandbox.safe_child_path("agent-1", "../outside.txt")


def test_safe_child_path_rejects_absolute_path_outside_sandbox(tmp_path):
    sandbox = AgentSandbox(base_path=str(tmp_path / "base"))
    sandbox.create("agent-1")
    outside = tmp_path / "outside.txt"

    with pytest.raises(ValueError, match="escapes"):
        sandbox.safe_child_path("agent-1", outside)


def test_safe_child_path_rejects_unknown_agent(tmp_path):
    sandbox = AgentSandbox(base_path=str(tmp_path))

    with pytest.raises(KeyError, match="missing-agent"):
        sandbox.safe_child_path("missing-agent", Path("file.txt"))
