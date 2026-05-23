import pytest

from src.sdk.decorators import task


class TestTaskDecorator:
    def test_task_metadata_is_available_on_returned_wrapper(self):
        @task(name="sync-user", retries=2, timeout=15)
        async def handle_user():
            return "ok"

        assert getattr(handle_user, "__task_config__") == {
            "name": "sync-user",
            "retries": 2,
            "timeout": 15,
        }

    @pytest.mark.asyncio
    async def test_task_wrapper_still_executes_wrapped_handler(self):
        @task(timeout=15)
        async def handle_user():
            return "ok"

        assert await handle_user() == "ok"
