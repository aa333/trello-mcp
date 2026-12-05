import importlib

import pytest
from mcp.shared.memory import create_connected_server_and_client_session

from trello_mcp import server
from trello_mcp.config import reset_config

DESTRUCTIVE = {"delete_board", "delete_card_attachment"}
CARD = {
    "id": "c1",
    "name": "Card",
    "url": "https://trello.com/c/c1",
    "idList": "l1",
    "idBoard": "b1",
}


@pytest.fixture
def destructives_disabled(monkeypatch):
    monkeypatch.setenv("TRELLO_DISABLE_DESTRUCTIVES", "true")
    reset_config()
    importlib.reload(server)
    yield
    monkeypatch.delenv("TRELLO_DISABLE_DESTRUCTIVES")
    reset_config()
    importlib.reload(server)


async def list_tool_names() -> set[str]:
    async with create_connected_server_and_client_session(server.mcp) as client:
        return {tool.name for tool in (await client.list_tools()).tools}


async def call(name: str, arguments: dict):
    async with create_connected_server_and_client_session(server.mcp) as client:
        return await client.call_tool(name, arguments)


async def test_destructive_set_matches_classification():
    assert server.DESTRUCTIVE_TOOLS == DESTRUCTIVE


async def test_off_lists_and_calls_destructive_tools(httpx_mock):
    assert DESTRUCTIVE <= await list_tool_names()
    httpx_mock.add_response(method="DELETE", json={"_value": None})
    httpx_mock.add_response(method="GET", json={"id": "b1", "name": "B"}, is_optional=True)
    result = await call("delete_board", {"board_id": "b1"})
    assert result.isError is False


async def test_off_allows_archive_via_update(httpx_mock):
    httpx_mock.add_response(method="PUT", json={**CARD, "closed": True})
    httpx_mock.add_response(method="GET", json=CARD, is_optional=True, is_reusable=True)
    result = await call("update_card", {"card_id": "c1", "closed": True})
    assert result.isError is False


@pytest.mark.usefixtures("destructives_disabled")
async def test_on_hides_destructive_tools():
    names = await list_tool_names()
    assert not DESTRUCTIVE & names
    assert {"create_board", "update_card", "archive_card"} <= names
    assert len(names) == 28 - len(DESTRUCTIVE)


@pytest.mark.usefixtures("destructives_disabled")
@pytest.mark.parametrize("name", sorted(DESTRUCTIVE))
async def test_on_refuses_destructive_calls(httpx_mock, name):
    result = await call(name, {"board_id": "b1", "card_id": "c1", "attachment_id": "a1"})
    assert result.isError is True
    assert not httpx_mock.get_requests()


@pytest.mark.usefixtures("destructives_disabled")
async def test_on_allows_archive_via_update(httpx_mock):
    httpx_mock.add_response(method="PUT", json={**CARD, "closed": True})
    httpx_mock.add_response(method="GET", json=CARD, is_optional=True, is_reusable=True)
    result = await call("update_card", {"card_id": "c1", "closed": True})
    assert result.isError is False


@pytest.mark.usefixtures("destructives_disabled")
async def test_on_allows_clearing_card_fields(httpx_mock):
    httpx_mock.add_response(method="PUT", json=CARD)
    httpx_mock.add_response(method="GET", json=CARD, is_optional=True, is_reusable=True)
    result = await call("update_card", {"card_id": "c1", "label_ids": [], "member_ids": []})
    assert result.isError is False
    assert [r.method for r in httpx_mock.get_requests()][0] == "PUT"
