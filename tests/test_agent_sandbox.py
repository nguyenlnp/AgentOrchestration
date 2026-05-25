from pathlib import Path

from src.agent.sandbox import AgentSandbox


def test_cleanup_all_returns_failed_agent_ids_and_continues(monkeypatch, tmp_path):
    sandbox = AgentSandbox(base_path=str(tmp_path))
    first_path = sandbox.create("agent-ok")
    failed_path = sandbox.create("agent-fail")
    third_path = sandbox.create("agent-later")

    def fake_rmtree(path):
        if Path(path) == failed_path:
            raise OSError("locked workspace")
        Path(path).rmdir()

    monkeypatch.setattr("src.agent.sandbox.shutil.rmtree", fake_rmtree)

    assert sandbox.cleanup_all() == ["agent-fail"]
    assert not first_path.exists()
    assert failed_path.exists()
    assert not third_path.exists()
    assert sandbox.get_path("agent-ok") is None
    assert sandbox.get_path("agent-fail") == failed_path
    assert sandbox.get_path("agent-later") is None


def test_cleanup_all_returns_empty_list_when_everything_is_removed(tmp_path):
    sandbox = AgentSandbox(base_path=str(tmp_path))
    first_path = sandbox.create("agent-one")
    second_path = sandbox.create("agent-two")

    assert sandbox.cleanup_all() == []
    assert not first_path.exists()
    assert not second_path.exists()
    assert sandbox.get_path("agent-one") is None
    assert sandbox.get_path("agent-two") is None
