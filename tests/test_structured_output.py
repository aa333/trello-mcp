import json

import httpx
import pytest
from mcp.shared.memory import create_connected_server_and_client_session

from trello_mcp import server

BOARD = {"id": "b1", "name": "Board", "url": "https://trello.com/b/b1", "closed": False}
CARD = {
    "id": "c1",
    "name": "Card",
    "url": "https://trello.com/c/c1",
    "idBoard": "b1",
    "idList": "l1",
    "board": BOARD,
    "list": {"id": "l1", "name": "List"},
}
ATTACHMENT = {"id": "a1", "name": "file.txt", "url": "https://trello.com/a1"}
CHECKLIST = {"id": "cl1", "name": "Checklist", "idCard": "c1"}

ROUTES = {
    ("GET", "/boards/b1"): BOARD,
    ("GET", "/cards/c1"): CARD,
    ("GET", "/cards/c1/attachments/a1"): ATTACHMENT,
    ("GET", "/checklists/cl1"): CHECKLIST,
    ("POST", "/boards"): BOARD,
    ("DELETE", "/boards/b1"): {"_value": None},
    ("POST", "/lists"): {"id": "l1", "name": "List", "closed": False, "pos": 1},
    ("POST", "/cards"): CARD,
    ("PUT", "/cards/c1"): CARD,
    ("POST", "/cards/c1/actions/comments"): {"id": "act1", "data": {"text": "hi"}},
    ("POST", "/cards/c1/attachments"): ATTACHMENT,
    ("DELETE", "/cards/c1/attachments/a1"): {"_value": None},
    ("POST", "/labels"): {"id": "lb1", "name": "Bug", "color": "red"},
    ("POST", "/cards/c1/checklists"): CHECKLIST,
    ("POST", "/checklists/cl1/checkItems"): {"id": "ci1", "name": "Item", "state": "incomplete"},
}

BOARD_REF = {"id": "b1", "name": "Board", "url": "https://trello.com/b/b1"}
LIST_REF = {"id": "l1", "name": "List", "url": None}
CARD_REF = {"id": "c1", "name": "Card", "url": "https://trello.com/c/c1"}
IN_CARD = {"card": CARD_REF, "list": LIST_REF, "board": BOARD_REF}
CARD_ENTITY = {"type": "card", **CARD_REF, "list": LIST_REF, "board": BOARD_REF}
ATTACHMENT_ENTITY = {"type": "attachment", **ATTACHMENT, **IN_CARD}

CASES = [
    ("create_board", {"name": "Board"}, {"type": "board", **BOARD_REF}),
    ("delete_board", {"board_id": "b1"}, {"type": "board", **BOARD_REF}),
    ("create_list", {"board_id": "b1", "name": "List"}, {"type": "list", **LIST_REF, "board": BOARD_REF}),
    ("create_card", {"list_id": "l1", "name": "Card"}, CARD_ENTITY),
    ("update_card", {"card_id": "c1", "name": "Card"}, CARD_ENTITY),
    ("move_card", {"card_id": "c1", "list_id": "l1"}, CARD_ENTITY),
    ("archive_card", {"card_id": "c1"}, CARD_ENTITY),
    (
        "add_card_comment",
        {"card_id": "c1", "text": "hi"},
        {"type": "comment", "id": "act1", "name": None, "url": None, **IN_CARD},
    ),
    ("add_card_attachment", {"card_id": "c1", "file_path": "FILE"}, ATTACHMENT_ENTITY),
    ("add_card_url_attachment", {"card_id": "c1", "url": "https://example.com"}, ATTACHMENT_ENTITY),
    ("delete_card_attachment", {"card_id": "c1", "attachment_id": "a1"}, ATTACHMENT_ENTITY),
    (
        "create_label",
        {"board_id": "b1", "name": "Bug"},
        {"type": "label", "id": "lb1", "name": "Bug", "url": None, "board": BOARD_REF},
    ),
    (
        "create_checklist",
        {"card_id": "c1", "name": "Checklist"},
        {"type": "checklist", "id": "cl1", "name": "Checklist", "url": None, **IN_CARD},
    ),
    (
        "add_checklist_item",
        {"checklist_id": "cl1", "name": "Item"},
        {
            "type": "check_item",
            "id": "ci1",
            "name": "Item",
            "url": None,
            "checklist": {"id": "cl1", "name": "Checklist", "url": None},
            **IN_CARD,
        },
    ),
]


def fake_trello(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, json=ROUTES[(request.method, request.url.path.removeprefix("/1"))])


async def call(name: str, arguments: dict):
    async with create_connected_server_and_client_session(server.mcp) as client:
        return await client.call_tool(name, arguments)


async def test_cases_cover_every_write_tool():
    tools = await server.mcp.list_tools()
    writes = {t.name for t in tools if not t.annotations.readOnlyHint}
    assert writes == {name for name, _, _ in CASES}
    assert all(t.outputSchema for t in tools if t.name in writes)


@pytest.mark.parametrize("name, arguments, expected", CASES, ids=[c[0] for c in CASES])
async def test_write_tool_entity(httpx_mock, tmp_path, name, arguments, expected):
    httpx_mock.add_callback(fake_trello, is_reusable=True)
    if arguments.get("file_path") == "FILE":
        upload = tmp_path / "file.txt"
        upload.write_text("hi")
        arguments = {**arguments, "file_path": str(upload)}

    result = await call(name, arguments)

    assert result.isError is False
    assert result.structuredContent["entity"] == expected
    # Text content stays the tool's own result, without the entity.
    text = json.loads(result.content[0].text)
    assert text == {k: v for k, v in result.structuredContent.items() if k != "entity"}
    for request in httpx_mock.get_requests():
        assert "test-key" not in str(request.url) and "test-token" not in str(request.url)


@pytest.mark.parametrize("failure", ["http_500", "network", "not_json"])
async def test_entity_falls_back_to_ids_when_details_fail(httpx_mock, failure):
    httpx_mock.add_response(method="PUT", json=CARD)
    if failure == "network":
        httpx_mock.add_exception(httpx.ConnectError("unreachable"), method="GET")
    elif failure == "not_json":
        httpx_mock.add_response(method="GET", text="<html>proxy error</html>")
    else:
        httpx_mock.add_response(method="GET", status_code=500)
    result = await call("update_card", {"card_id": "c1", "name": "Card"})
    assert result.isError is False
    assert result.structuredContent["entity"] == {
        "type": "card",
        **CARD_REF,
        "list": {"id": "l1", "name": None, "url": None},
        "board": {"id": "b1", "name": None, "url": None},
    }


async def test_failed_write_keeps_error_shape(httpx_mock):
    httpx_mock.add_response(method="POST", status_code=404)
    result = await call("create_card", {"list_id": "missing", "name": "Card"})
    assert result.isError is True
    assert set(result.structuredContent) == {
        "errorCategory", "isRetryable", "message", "attemptedQuery",
        "suggestedAlternative", "changeApplied", "statusCode", "retryAfter",
    }
    assert result.structuredContent["errorCategory"] == "NOT_FOUND"
    assert result.structuredContent["changeApplied"] == "no"
    assert result.structuredContent["attemptedQuery"] == "create_card list_id=missing name=Card description= position=bottom"
