import pytest

from src.sdk.decorators import task


def test_task_rejects_zero_timeout():
    with pytest.raises(ValueError, match="timeout must be a positive number"):
        task(timeout=0)


def test_task_rejects_negative_timeout():
    with pytest.raises(ValueError, match="timeout must be a positive number"):
        task(timeout=-1)


def test_task_accepts_positive_timeout():
    @task(timeout=1)
    async def handler():
        return "ok"

    assert getattr(handler, "__task_config__")["timeout"] == 1