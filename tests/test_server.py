import httpx
from mcp.shared.memory import create_connected_server_and_client_session

from trello_mcp import server


async def call(name: str, arguments: dict):
    async with create_connected_server_and_client_session(server.mcp) as client:
        return await client.call_tool(name, arguments)


async def test_error_result_shape(httpx_mock):
    httpx_mock.add_response(status_code=404)
    result = await call("get_board", {"board_id": "missing"})
    assert result.isError is True
    assert result.structuredContent["status_code"] == 404
    assert "error" in result.structuredContent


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


DESTRUCTIVE = {"delete_board", "delete_card_attachment", "archive_card", "update_card"}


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


async def test_network_error_has_no_status_code(httpx_mock):
    httpx_mock.add_exception(httpx.ConnectTimeout("timed out"))
    result = await call("get_board", {"board_id": "b1"})
    assert result.isError is True
    assert result.structuredContent is None
