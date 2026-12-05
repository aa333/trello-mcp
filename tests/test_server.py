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
