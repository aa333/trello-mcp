# Trello MCP Server

[![MCP](https://img.shields.io/badge/MCP-Compatible-blue)](https://modelcontextprotocol.io)
[![PyPI](https://img.shields.io/pypi/v/trello-mcp)](https://pypi.org/project/trello-mcp/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)

An MCP server for the Trello REST API. Manage boards, lists, cards, labels, checklists, and more from any MCP-compatible client.

## Tools

28 tools cover boards, lists, cards, comments, attachments, labels, checklists, search and card history. [CONTRACT.md](CONTRACT.md) lists every tool with its inputs, annotations, result shapes and errors.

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

With `TRELLO_DISABLE_DESTRUCTIVES=true`, tools that permanently delete a board or an attachment are not listed and cannot be called. Edits stay available, including archiving a card and clearing its fields. [CONTRACT.md](CONTRACT.md) marks which tools are hidden.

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
