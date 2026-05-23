import asyncio
import contextvars

import pytest

from src.agent.executor import AgentExecutor


request_context = contextvars.ContextVar("request_context", default="root")


@pytest.mark.asyncio
async def test_nested_execution_restores_parent_context():
    executor = AgentExecutor()
    seen = []

    async def nested_handler(agent_id, task):
        seen.append(("nested-start", request_context.get()))
        request_context.set("nested-mutated")
        seen.append(("nested-end", request_context.get()))
        return "nested-ok"

    async def outer_handler(agent_id, task):
        request_context.set("outer")
        nested_id = await executor.execute("nested-agent", {"id": "nested"}, nested_handler)
        seen.append(("outer-after-nested", request_context.get()))
        return {"nested_id": nested_id, "context": request_context.get()}

    request_context.set("caller")
    outer_id = await executor.execute("outer-agent", {"id": "outer"}, outer_handler)

    assert request_context.get() == "caller"
    assert seen == [
        ("nested-start", "outer"),
        ("nested-end", "nested-mutated"),
        ("outer-after-nested", "outer"),
    ]
    outer_result = executor.get_result(outer_id)
    assert outer_result is not None
    assert outer_result["result"]["context"] == "outer"


@pytest.mark.asyncio
async def test_cancellation_records_single_terminal_result():
    executor = AgentExecutor()
    started = asyncio.Event()

    async def handler(agent_id, task):
        started.set()
        await asyncio.sleep(10)

    execute_task = asyncio.create_task(executor.execute("agent", {"id": "slow"}, handler))
    await started.wait()

    execution_id = next(iter(executor._active_tasks))
    assert executor.cancel(execution_id) is True
    returned_id = await execute_task

    assert returned_id == execution_id
    cancelled_result = executor.get_result(execution_id)
    assert cancelled_result is not None
    assert cancelled_result["status"] == "cancelled"
    assert execution_id not in executor._active_tasks
