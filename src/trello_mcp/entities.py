"""Details of the entity affected by the write for structured tool output."""

import logging
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

from trello_mcp.client import TrelloClient
from trello_mcp.exceptions import TrelloError

logger = logging.getLogger(__name__)


class EntityRef(BaseModel):
    id: str
    name: str | None = None
    url: str | None = None


class Entity(BaseModel):
    type: Literal[
        "board", "list", "card", "comment", "attachment", "label", "checklist", "check_item"
    ]
    id: str
    name: str | None = None
    url: str | None = None
    card: EntityRef | None = None
    checklist: EntityRef | None = None
    list: EntityRef | None = None
    board: EntityRef | None = None


class WriteResult(BaseModel):
    """Output schema of write tools: the tool's own fields plus `entity` (absent on errors)."""

    model_config = ConfigDict(extra="allow")
    entity: Entity | None = None


def _ref(id: str | None, name: str | None = None, url: str | None = None) -> dict | None:
    return {"id": id, "name": name, "url": url or None} if id else None


def _entity(
    type: str, id: str, name: str | None = None, url: str | None = None, **containers: Any
) -> dict[str, Any]:
    entity = {"type": type, "id": id, "name": name, "url": url or None}
    entity.update({key: ref for key, ref in containers.items() if ref})
    return entity


async def _get_context(endpoint: str, params: dict[str, Any]) -> dict[str, Any]:
    """GET extra details; a failure gives {} so it never fails the write itself."""
    try:
        return await TrelloClient().get(endpoint, params=params)
    except TrelloError as exc:
        logger.warning("Could not load entity details from %s: %s", endpoint, exc)
        return {}


async def _board_ref(board_id: str) -> dict | None:
    board = await _get_context(f"/boards/{board_id}", {"fields": "name,url"})
    return _ref(board_id, board.get("name"), board.get("url"))


async def _card_refs(card_id: str) -> dict[str, dict | None]:
    """Return refs for a card, its board and its list in one request."""
    card = await _get_context(
        f"/cards/{card_id}",
        {
            "fields": "name,url,idBoard,idList",
            "board": "true",
            "board_fields": "name,url",
            "list": "true",
            "list_fields": "name",
        },
    )
    board = card.get("board") or {}
    lst = card.get("list") or {}
    return {
        "card": _ref(card_id, card.get("name"), card.get("url")),
        "board": _ref(card.get("idBoard"), board.get("name"), board.get("url")),
        "list": _ref(card.get("idList"), lst.get("name")),
    }


def for_board(board: dict[str, Any]) -> dict[str, Any]:
    return _entity("board", board["id"], board["name"], board["url"])


async def for_board_id(board_id: str) -> dict[str, Any]:
    """Load board details, e.g. before the board is deleted."""
    board = await _get_context(f"/boards/{board_id}", {"fields": "name,url"})
    return _entity("board", board_id, board.get("name"), board.get("url"))


async def for_list(lst: dict[str, Any], board_id: str) -> dict[str, Any]:
    return _entity("list", lst["id"], lst["name"], board=await _board_ref(board_id))


async def for_card(card: dict[str, Any]) -> dict[str, Any]:
    refs = await _card_refs(card["id"])
    return _entity(
        "card",
        card["id"],
        card["name"],
        card["url"],
        list=refs["list"] or _ref(card["list_id"]),
        board=refs["board"] or _ref(card["board_id"]),
    )


async def for_comment(comment: dict[str, Any], card_id: str) -> dict[str, Any]:
    return _entity("comment", comment["id"], **await _card_refs(card_id))


async def for_attachment(attachment: dict[str, Any], card_id: str) -> dict[str, Any]:
    return _entity(
        "attachment",
        attachment["id"],
        attachment["name"],
        attachment["url"],
        **await _card_refs(card_id),
    )


async def for_attachment_id(card_id: str, attachment_id: str) -> dict[str, Any]:
    """Load attachment details, e.g. before the attachment is deleted."""
    attachment = await _get_context(
        f"/cards/{card_id}/attachments/{attachment_id}", {"fields": "name,url"}
    )
    return _entity(
        "attachment",
        attachment_id,
        attachment.get("name"),
        attachment.get("url"),
        **await _card_refs(card_id),
    )


async def for_label(label: dict[str, Any], board_id: str) -> dict[str, Any]:
    return _entity("label", label["id"], label["name"], board=await _board_ref(board_id))


async def for_checklist(checklist: dict[str, Any], card_id: str) -> dict[str, Any]:
    return _entity(
        "checklist", checklist["id"], checklist["name"], **await _card_refs(card_id)
    )


async def for_check_item(item: dict[str, Any], checklist_id: str) -> dict[str, Any]:
    checklist = await _get_context(f"/checklists/{checklist_id}", {"fields": "name,idCard"})
    card_refs = await _card_refs(checklist["idCard"]) if checklist.get("idCard") else {}
    return _entity(
        "check_item",
        item["id"],
        item["name"],
        checklist=_ref(checklist_id, checklist.get("name")),
        **card_refs,
    )
