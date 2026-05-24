import sys

from src.agent.runtime import AgentRuntime, RuntimeState


def test_start_fails_closed_when_policy_engine_unavailable():
    def unavailable_policy(agent_id, command, env):
        raise RuntimeError("policy backend down")

    runtime = AgentRuntime(policy_engine=unavailable_policy)

    assert runtime.start("agent-1", [sys.executable, "-c", "print('should not run')"]) is False
    assert runtime.get_state("agent-1") is RuntimeState.CRASHED
    assert runtime.get_terminal_outcome("agent-1") == "policy_unavailable"
    assert runtime.is_running("agent-1") is False


def test_start_fails_closed_when_policy_denies_transition():
    runtime = AgentRuntime(policy_engine=lambda agent_id, command, env: False)

    assert runtime.start("agent-2", [sys.executable, "-c", "print('denied')"]) is False
    assert runtime.get_state("agent-2") is RuntimeState.STOPPED
    assert runtime.get_terminal_outcome("agent-2") is None
    assert runtime.is_running("agent-2") is False
