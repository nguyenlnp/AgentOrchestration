from src.agent.registry import AgentRegistry, AgentStatus


def test_heartbeat_does_not_revive_terminal_agent():
    registry = AgentRegistry()
    agent_id = registry.register("worker", "runtime.worker")

    assert registry.update_status(agent_id, AgentStatus.STOPPED)
    assert registry.record_heartbeat(agent_id) is False

    agent = registry.get(agent_id)
    assert agent is not None
    assert agent["status"] == AgentStatus.STOPPED.value
    assert "last_heartbeat_at" not in agent


def test_status_update_does_not_revive_terminal_agent():
    registry = AgentRegistry()
    agent_id = registry.register("worker", "runtime.worker")

    assert registry.update_status(agent_id, AgentStatus.TERMINATED)
    assert registry.update_status(agent_id, AgentStatus.RUNNING) is False

    agent = registry.get(agent_id)
    assert agent is not None
    assert agent["status"] == AgentStatus.TERMINATED.value


def test_heartbeat_records_active_worker_once():
    registry = AgentRegistry()
    agent_id = registry.register("worker", "runtime.worker")
    assert registry.update_status(agent_id, AgentStatus.PAUSED)

    assert registry.record_heartbeat(agent_id, timestamp=123.0) is True

    agent = registry.get(agent_id)
    assert agent is not None
    assert agent["status"] == AgentStatus.RUNNING.value
    assert agent["last_heartbeat_at"] == 123.0