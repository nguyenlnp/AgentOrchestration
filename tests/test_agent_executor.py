from typing import Any

import pytest

from src.agent.executor import AgentExecutor


def test_executor_rejects_zero_max_concurrent():
    with pytest.raises(ValueError, match="max_concurrent must be a positive integer"):
        AgentExecutor(max_concurrent=0)


def test_executor_rejects_negative_max_concurrent():
    with pytest.raises(ValueError, match="max_concurrent must be a positive integer"):
        AgentExecutor(max_concurrent=-1)


def test_executor_rejects_non_integer_max_concurrent():
    invalid_limit: Any = "5"

    with pytest.raises(ValueError, match="max_concurrent must be a positive integer"):
        AgentExecutor(max_concurrent=invalid_limit)


def test_executor_accepts_positive_max_concurrent():
    executor = AgentExecutor(max_concurrent=2)

    assert executor.max_concurrent == 2
