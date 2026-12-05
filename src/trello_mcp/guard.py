from typing import Any

from trello_mcp.client import TrelloClient
from trello_mcp.config import destructives_disabled
from trello_mcp.exceptions import TrelloDestructiveDisabledError

_DISABLED = "disabled by TRELLO_DISABLE_DESTRUCTIVES"


def _blocked(action: str) -> TrelloDestructiveDisabledError:
    return TrelloDestructiveDisabledError(f"{action} is {_DISABLED}", status_code=403)


async def check_card_update(
    card_id: str,
    closed: bool | None,
    label_ids: list[str] | None,
    member_ids: list[str] | None,
) -> None:
    """Refuse card archiving and label or member removal when destructives are disabled."""
    if not destructives_disabled():
        return
    if closed:
        raise _blocked("Archiving a card")
    if label_ids is None and member_ids is None:
        return

    card: dict[str, Any] = await TrelloClient().get(
        f"/cards/{card_id}", params={"fields": "idLabels,idMembers"}
    )
    if label_ids is not None and set(card.get("idLabels", [])) - set(label_ids):
        raise _blocked("Removing labels from a card")
    if member_ids is not None and set(card.get("idMembers", [])) - set(member_ids):
        raise _blocked("Removing members from a card")
