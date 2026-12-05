# Trello MCP Server

[![MCP](https://img.shields.io/badge/MCP-Compatible-blue)](https://modelcontextprotocol.io)
[![PyPI](https://img.shields.io/pypi/v/trello-mcp)](https://pypi.org/project/trello-mcp/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)

An MCP server for the Trello REST API. Manage boards, lists, cards, labels, checklists, and more from any MCP-compatible client.

## Tools

| Tool | Description | Access |
|------|-------------|--------|
| `list_my_boards` | List all boards for the authenticated user | read |
| `create_board` | Create a new board | write |
| `delete_board` | Permanently delete a board | destructive |
| `get_board` | Get details of a single board | read |
| `get_board_lists` | Get all lists on a board | read |
| `create_list` | Create a new list on a board | write |
| `get_list_cards` | Get all cards in a list | read |
| `get_board_cards` | Get all cards on a board | read |
| `get_card` | Get details of a single card | read |
| `create_card` | Create a new card in a list | write |
| `update_card` | Update one or more fields on a card | destructive |
| `move_card` | Move a card to a different list/board | write |
| `archive_card` | Archive (close) a card | write |
| `get_card_comments` | Get all comments on a card | read |
| `add_card_comment` | Add a comment to a card | write |
| `get_card_attachments` | Get all attachments on a card | read |
| `add_card_attachment` | Upload a file as an attachment to a card | write |
| `add_card_url_attachment` | Attach a URL to a card | write |
| `delete_card_attachment` | Delete an attachment from a card | destructive |
| `get_board_labels` | Get all labels on a board | read |
| `create_label` | Create a label on a board | write |
| `get_card_checklists` | Get all checklists on a card | read |
| `get_checklist` | Get a checklist and its items | read |
| `create_checklist` | Create a checklist on a card | write |
| `add_checklist_item` | Add an item to a checklist | write |
| `get_me` | Get the authenticated member's profile | read |
| `search_trello` | Search for cards and/or boards | read |
| `get_card_history` | Get the action history of a card (moves, edits, comments, etc.) | read |

Every tool sets the MCP `readOnlyHint` annotation: `true` for read tools, `false` otherwise. Write tools also set `destructiveHint`: `true` for destructive tools, `false` for the rest.

## Prerequisites

1. Go to [trello.com/power-ups/admin](https://trello.com/power-ups/admin) and create a new Power-Up
2. Copy your **API Key**
3. Generate a **Token** using the link on the same page

The server sends the key and token in the `Authorization` header, never in request URLs.

## Installation

```bash
uvx trello-mcp
```

Or install from PyPI:

```bash
pip install trello-mcp
```

## Usage

### Claude Desktop / Claude Code

Add to your `.mcp.json`:

```json
{
  "mcpServers": {
    "trello": {
      "command": "uvx",
      "args": ["trello-mcp"],
      "env": {
        "TRELLO_API_KEY": "your-api-key",
        "TRELLO_TOKEN": "your-token"
      }
    }
  }
}
```

## Environment Variables

| Variable | Required | Description |
|----------|:--------:|-------------|
| `TRELLO_API_KEY` | Yes | API key from Trello Power-Up admin |
| `TRELLO_TOKEN` | Yes | User token generated for your API key |
| `TRELLO_DISABLE_DESTRUCTIVES` | No | Set to `true` (or `1`, `yes`, `on`) to disable destructive actions. Default: off |

### Disabling destructive actions

With `TRELLO_DISABLE_DESTRUCTIVES=true`, these tools are not listed and cannot be called: `delete_board`, `delete_card_attachment` and `create_board`. Archiving is reversible, so `archive_card` stays available.

`update_card` stays available, but refuses to remove labels or members from a card. A refused call returns an error result with `status_code` 403.

## Structured output

Results are returned as JSON text and, when the result is an object, also as `structuredContent`. Errors set `isError` and return `{"error": "...", "status_code": 404}`.

Write tools declare an output schema. Their structured content holds the same fields as the text, plus an `entity` object with the affected entity:

```json
{
  "type": "card",
  "id": "...",
  "name": "Fix login",
  "url": "https://trello.com/c/...",
  "list": {"id": "...", "name": "Doing", "url": null},
  "board": {"id": "...", "name": "Product", "url": "https://trello.com/b/..."}
}
```

`type` is one of `board`, `list`, `card`, `comment`, `attachment`, `label`, `checklist` or `check_item`. The containers that apply are included: `card`, `checklist`, `list` and `board`. Fields Trello does not provide, such as a comment name, are `null`.

To fill in container names, a write tool makes one or two extra read requests. If they fail, the write still succeeds and the containers carry IDs only.

## Development

```bash
git clone https://github.com/stucchi/trello-mcp.git
cd trello-mcp
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

## License

MIT

<!-- mcp-name: io.github.stucchi/trello -->
