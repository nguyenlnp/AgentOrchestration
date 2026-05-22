import pytest

from src.sdk.agent import BaseAgent


class DummyAgent(BaseAgent):
    async def setup(self):
        pass

    async def handle_task(self, task):
        return task

    async def cleanup(self):
        pass


def test_set_metadata_rejects_empty_key():
    agent = DummyAgent("agent-1", "Test Agent")

    with pytest.raises(ValueError, match="non-empty"):
        agent.set_metadata("", "value")

    assert agent.get_metadata("", "missing") == "missing"


def test_set_metadata_rejects_non_string_key():
    agent = DummyAgent("agent-1", "Test Agent")

    with pytest.raises(TypeError, match="string"):
        agent.set_metadata(None, "value")  # type: ignore[arg-type]


def test_set_metadata_accepts_non_empty_string_key():
    agent = DummyAgent("agent-1", "Test Agent")

    agent.set_metadata("region", "us-east-1")

    assert agent.get_metadata("region") == "us-east-1"
