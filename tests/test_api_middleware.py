import asyncio

import pytest
from starlette.requests import Request
from starlette.responses import PlainTextResponse
from starlette.types import Scope

from src.api.middleware import LoggingMiddleware, TimeoutMiddleware


async def dummy_app(scope, receive, send):
    return None


def make_request() -> Request:
    scope: Scope = {
        "type": "http",
        "method": "GET",
        "path": "/stream",
        "headers": [],
        "query_string": b"",
        "server": ("testserver", 80),
        "client": ("127.0.0.1", 1234),
        "scheme": "http",
    }
    return Request(scope)


@pytest.mark.asyncio
async def test_timeout_middleware_allows_normal_request_and_clears_state():
    middleware = TimeoutMiddleware(app=dummy_app, timeout_seconds=0.1)
    request = make_request()

    async def call_next(req):
        assert req.state.timeout_seconds == 0.1
        return PlainTextResponse("ok")

    response = await middleware.dispatch(request, call_next)

    assert response.status_code == 200
    assert response.headers["X-Request-Timeout"] == "false"
    assert not hasattr(request.state, "timeout_seconds")


@pytest.mark.asyncio
async def test_timeout_middleware_rejects_slow_streaming_work_and_clears_state():
    middleware = TimeoutMiddleware(app=dummy_app, timeout_seconds=0.01)
    request = make_request()

    async def call_next(req):
        await asyncio.sleep(0.1)
        return PlainTextResponse("late")

    response = await middleware.dispatch(request, call_next)

    assert response.status_code == 504
    assert response.headers["X-Request-Timeout"] == "true"
    assert response.body == b"Request timed out"
    assert not hasattr(request.state, "timeout_seconds")


@pytest.mark.asyncio
async def test_timeout_middleware_clears_state_when_handler_raises():
    middleware = TimeoutMiddleware(app=dummy_app, timeout_seconds=0.1)
    request = make_request()

    async def call_next(req):
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError):
        await middleware.dispatch(request, call_next)

    assert not hasattr(request.state, "timeout_seconds")


@pytest.mark.asyncio
async def test_logging_middleware_logs_exception_without_query_string(caplog):
    middleware = LoggingMiddleware(app=dummy_app)
    request = make_request()

    async def call_next(req):
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError):
        await middleware.dispatch(request, call_next)

    assert "Request failed" in caplog.text
    assert "secret" not in caplog.text
