import httpx
import pytest
from mcp.shared.memory import create_connected_server_and_client_session

from trello_mcp import server


async def call(name: str, arguments: dict):
    async with create_connected_server_and_client_session(server.mcp) as client:
        return await client.call_tool(name, arguments)


async def test_error_result_shape(httpx_mock):
    httpx_mock.add_response(status_code=404)
    result = await call("get_board", {"board_id": "missing"})
    assert result.isError is True
    assert result.structuredContent == {
        "errorCategory": "NOT_FOUND",
        "isRetryable": False,
        "message": "Board missing not found",
        "attemptedQuery": "get_board board_id=missing",
        "suggestedAlternative": result.structuredContent["suggestedAlternative"],
        "statusCode": 404,
        "retryAfter": None,
    }
    assert result.content[0].text.startswith("Board missing not found (404). Retrying won't help. Try instead:")


@pytest.mark.parametrize(
    "status, headers, category, retryable",
    [
        (401, {}, "AUTH", False),
        (403, {}, "PERMISSION_DENIED", False),
        (400, {}, "VALIDATION_ERROR", False),
        (429, {"Retry-After": "7"}, "RATE_LIMIT", True),
        (503, {}, "SERVER_ERROR", True),
        (418, {}, "UNKNOWN", False),
    ],
)
async def test_http_error_categories(httpx_mock, status, headers, category, retryable):
    httpx_mock.add_response(status_code=status, headers=headers, text="nope")
    result = await call("get_board", {"board_id": "b1"})
    error = result.structuredContent
    assert (error["errorCategory"], error["isRetryable"], error["statusCode"]) == (category, retryable, status)
    assert error["retryAfter"] == (7 if status == 429 else None)


async def test_success_result_has_structured_content(httpx_mock):
    httpx_mock.add_response(
        json={"id": "b1", "name": "Board", "url": "https://trello.com/b/b1", "closed": False}
    )
    result = await call("get_board", {"board_id": "b1"})
    assert result.isError is False
    assert result.structuredContent["id"] == "b1"


async def list_tools():
    async with create_connected_server_and_client_session(server.mcp) as client:
        return (await client.list_tools()).tools


DESTRUCTIVE = {"delete_board", "delete_card_attachment"}


async def test_every_tool_has_annotations():
    tools = await list_tools()
    assert len(tools) == 28
    for tool in tools:
        hints = tool.annotations
        assert hints is not None and hints.readOnlyHint is not None, tool.name
        if hints.readOnlyHint:
            assert hints.destructiveHint is None, tool.name
        else:
            assert hints.destructiveHint is (tool.name in DESTRUCTIVE), tool.name


async def test_read_only_tools_are_reads():
    tools = await list_tools()
    read_only = {t.name for t in tools if t.annotations.readOnlyHint}
    assert all(name.startswith(("get_", "list_", "search_")) for name in read_only)
    assert len(read_only) == 14


async def test_read_network_error_omits_change_applied(httpx_mock):
    httpx_mock.add_exception(httpx.ConnectTimeout("timed out"))
    result = await call("get_board", {"board_id": "b1"})
    assert result.isError is True
    assert result.structuredContent["errorCategory"] == "TIMEOUT"
    assert result.structuredContent["statusCode"] is None
    assert "changeApplied" not in result.structuredContent


@pytest.mark.parametrize(
    "exc, category, change",
    [
        (httpx.ConnectError("refused"), "NETWORK", "no"),
        (httpx.ConnectTimeout("slow"), "TIMEOUT", "no"),
        (httpx.ReadTimeout("slow"), "TIMEOUT", "unknown"),
        (httpx.RemoteProtocolError("dropped"), "NETWORK", "unknown"),
    ],
)
async def test_write_network_error_reports_change_applied(httpx_mock, exc, category, change):
    httpx_mock.add_exception(exc)
    result = await call("add_card_comment", {"card_id": "c1", "text": "hi"})
    error = result.structuredContent
    assert (error["errorCategory"], error["isRetryable"], error["changeApplied"]) == (category, True, change)
    if change == "unknown":
        assert "check the entity before retrying" in error["suggestedAlternative"]


async def test_unexpected_failure_is_unknown(tmp_path):
    result = await call("add_card_attachment", {"card_id": "c1", "file_path": str(tmp_path / "missing.txt")})
    error = result.structuredContent
    assert error["errorCategory"] == "UNKNOWN"
    assert error["message"].startswith("Unexpected FileNotFoundError")


@pytest.mark.parametrize("status, change", [(404, "no"), (502, "unknown")])
async def test_write_http_error_reports_change_applied(httpx_mock, status, change):
    httpx_mock.add_response(status_code=status)
    result = await call("add_card_comment", {"card_id": "c1", "text": "hi"})
    assert result.structuredContent["changeApplied"] == change
