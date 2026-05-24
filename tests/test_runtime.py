import signal
from unittest.mock import patch

from src.agent.runtime import AgentRuntime, RuntimeState


class FakeProcess:
    def __init__(self):
        self.pid = 1234
        self.signals = []
        self.returncode = None

    def poll(self):
        return self.returncode

    def send_signal(self, sig):
        self.signals.append(sig)

    def wait(self, timeout=None):
        self.returncode = 0

    def kill(self):
        self.returncode = -9


def test_resume_paused_agent_is_version_guarded_and_idempotent():
    runtime = AgentRuntime()
    proc = FakeProcess()

    with patch("src.agent.runtime.subprocess.Popen", return_value=proc):
        assert runtime.start("agent-1", ["worker"])

    assert runtime.pause("agent-1")
    paused_version = runtime.get_state_version("agent-1")

    assert runtime.resume("agent-1", expected_version=paused_version)
    assert runtime.get_state("agent-1") == RuntimeState.RUNNING
    assert proc.signals == [signal.SIGSTOP, signal.SIGCONT]

    assert not runtime.resume("agent-1", expected_version=paused_version)
    metrics = runtime.metrics.snapshot()["counters"]
    assert metrics["runtime_resume_rejected_stale_version"] == 1


def test_resume_rejects_invalid_state_without_side_effects():
    runtime = AgentRuntime()
    proc = FakeProcess()

    with patch("src.agent.runtime.subprocess.Popen", return_value=proc):
        assert runtime.start("agent-2", ["worker"])

    running_version = runtime.get_state_version("agent-2")
    assert not runtime.resume("agent-2", expected_version=running_version)
    assert proc.signals == []
    metrics = runtime.metrics.snapshot()["counters"]
    assert metrics["runtime_resume_rejected_invalid_state"] == 1
