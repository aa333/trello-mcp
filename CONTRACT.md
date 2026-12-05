# Client contract

This file describes what clients can rely on: tool names, inputs, annotations, result shapes, errors and authentication. Anything not listed here (for example the wording of error messages) can change.

## Tools

Types are JSON Schema types. `?` marks an optional input, with its default. `read` is `readOnlyHint`, `destr.` is `destructiveHint` (unset on read tools), `hidden` tells whether `TRELLO_DISABLE_DESTRUCTIVES=true` removes the tool.

### Read tools

All have `readOnlyHint: true`, no `destructiveHint`, and are never hidden.

| Tool | Purpose | Inputs |
|---|---|---|
| `list_my_boards` | List boards of the authenticated user | none |
| `get_board` | Get one board | `board_id: string` |
| `get_board_lists` | Get the lists on a board | `board_id: string` |
| `get_list_cards` | Get the cards in a list | `list_id: string` |
| `get_board_cards` | Get the cards on a board | `board_id: string` |
| `get_card` | Get one card | `card_id: string` |
| `get_card_comments` | Get the comments on a card | `card_id: string` |
| `get_card_history` | Get the action history of a card | `card_id: string`, `filter?: string = "all"`, `limit?: integer = 50` |
| `get_card_attachments` | Get the attachments on a card | `card_id: string` |
| `get_board_labels` | Get the labels on a board | `board_id: string` |
| `get_card_checklists` | Get the checklists on a card | `card_id: string` |
| `get_checklist` | Get a checklist and its items | `checklist_id: string` |
| `get_me` | Get the authenticated member | none |
| `search_trello` | Search cards and boards | `query: string`, `model_types?: string = "cards,boards"`, `board_ids?: string[] \| null`, `cards_limit?: integer = 10`, `boards_limit?: integer = 5` |

### Write tools

All have `readOnlyHint: false`.

| Tool | Purpose | Inputs | destr. | hidden |
|---|---|---|---|---|
| `create_board` | Create a board | `name: string`, `description?: string = ""`, `default_lists?: boolean = true` | false | yes |
| `delete_board` | Delete a board permanently | `board_id: string` | true | yes |
| `create_list` | Create a list on a board | `board_id: string`, `name: string`, `position?: string = "bottom"` | false | no |
| `create_card` | Create a card in a list | `list_id: string`, `name: string`, `description?: string = ""`, `position?: string = "bottom"`, `due?: string \| null`, `label_ids?: string[] \| null`, `member_ids?: string[] \| null` | false | no |
| `update_card` | Update card fields | `card_id: string`, and optional, all `null` by default: `name: string`, `description: string`, `closed: boolean`, `list_id: string`, `board_id: string`, `position: string`, `due: string`, `due_complete: boolean`, `label_ids: string[]`, `member_ids: string[]` | true | no (see below) |
| `move_card` | Move a card to a list, optionally on another board | `card_id: string`, `list_id: string`, `board_id?: string \| null` | false | no |
| `archive_card` | Archive (close) a card; reversible | `card_id: string` | false | no |
| `add_card_comment` | Comment on a card | `card_id: string`, `text: string` | false | no |
| `add_card_attachment` | Upload a file from the server's disk to a card | `card_id: string`, `file_path: string`, `name?: string \| null` | false | no |
| `add_card_url_attachment` | Attach a URL to a card | `card_id: string`, `url: string`, `name?: string \| null` | false | no |
| `delete_card_attachment` | Delete an attachment | `card_id: string`, `attachment_id: string` | true | yes |
| `create_label` | Create a label on a board | `board_id: string`, `name: string`, `color?: string = "blue"` | false | no |
| `create_checklist` | Create a checklist on a card | `card_id: string`, `name: string` | false | no |
| `add_checklist_item` | Add an item to a checklist | `checklist_id: string`, `name: string`, `checked?: boolean = false` | false | no |

`update_card` is destructive because it can replace a card's labels and members. With `TRELLO_DISABLE_DESTRUCTIVES=true` it stays listed but refuses `label_ids` or `member_ids` that would drop an ID the card has now. Archiving (`closed: true`) is allowed: it is reversible. A refused call is an error with `status_code` 403 and makes no write.

## Success output

The text content is the tool's result as JSON (indented with 2 spaces). When that result is an object, `structuredContent` holds the same object. Array results (for example `list_my_boards`) have no `structuredContent`.

### Write tools

Write tools declare an `outputSchema`. Their `structuredContent` is the text object plus one extra key, `entity`. The text never contains `entity`.

```json
{
  "type": "card",
  "id": "5f1...",
  "name": "Fix login",
  "url": "https://trello.com/c/...",
  "list": {"id": "5f0...", "name": "Doing", "url": null},
  "board": {"id": "5e9...", "name": "Product", "url": "https://trello.com/b/..."}
}
```

- `type`, `id`, `name` and `url` are always present. `name` and `url` can be `null`.
- Container keys (`card`, `checklist`, `list`, `board`) appear only when known. Each is `{id, name, url}`; `name` and `url` can be `null`.
- The details are read after the write, so they show the new state, for example the new list after a move. For deletes they are read before the delete.
- Container names come from one or two extra GET requests. If those fail, the write still reports success. Card writes then carry `list` and `board` with IDs only; other tools carry the containers whose IDs they know and leave the rest out.

| Tool | Text content fields | `entity.type` | `entity` name / url | Containers |
|---|---|---|---|---|
| `create_board` | `id, name, description, url, closed` | `board` | board name / board url | none |
| `delete_board` | `deleted: true, board_id` | `board` | board name / board url | none |
| `create_list` | `id, name, closed, position` | `list` | list name / `null` | `board` |
| `create_card`, `update_card`, `move_card`, `archive_card` | `id, name, description, url, closed, list_id, board_id, position, due, due_complete, labels[{id, name, color}]` | `card` | card name / card url | `list`, `board` |
| `add_card_comment` | `id, text, date, member, username` | `comment` | `null` / `null` | `card`, `list`, `board` |
| `add_card_attachment`, `add_card_url_attachment` | `id, name, url, bytes, mime_type, date, is_upload` | `attachment` | attachment name / attachment url | `card`, `list`, `board` |
| `delete_card_attachment` | `deleted: true, attachment_id` | `attachment` | attachment name / attachment url | `card`, `list`, `board` |
| `create_label` | `id, name, color` | `label` | label name / `null` | `board` |
| `create_checklist` | `id, name, card_id, items: []` | `checklist` | checklist name / `null` | `card`, `list`, `board` |
| `add_checklist_item` | `id, name, state, position` | `check_item` | item name / `null` | `checklist`, `card`, `list`, `board` |

Lists and checklists have no url, so their container refs carry `url: null`.

## Error output

### Trello and policy errors

The result has `isError: true`. The text content and `structuredContent` both hold:

```json
{"error": "Rate limited by Trello API. Try again shortly.", "status_code": 429}
```

| `status_code` | Meaning |
|---|---|
| 401 | Key or token rejected, for example a revoked token. The message does not include Trello's response body. |
| 404 | Resource not found, or not visible to the token. |
| 429 | Rate limited by Trello. |
| 403 | Refused by `TRELLO_DISABLE_DESTRUCTIVES` (message names the variable), or a Trello permission error. |
| other 4xx, 5xx | Trello error. The message includes up to 200 characters of Trello's response body. |

### Other failures

These results have `isError: true`, a text message and **no** `structuredContent`:

- Network errors and timeouts (30 s per request, 60 s for uploads): text `Error executing tool <name>: <reason>`.
- Other unexpected failures, such as invalid inputs or a missing file for `add_card_attachment`: the same `Error executing tool <name>: ...` form.
- A call to a hidden or unknown tool: text `Unknown tool: <name>`.

### Retry guidance

- Retry 429 and 5xx with backoff.
- Network errors and timeouts can be retried, but a write may already have happened. Check before you retry a write.
- Do not retry other 4xx errors or policy refusals.

## Authentication

Every request sends the credentials in a header, never in the URL:

```
Authorization: OAuth oauth_consumer_key="<TRELLO_API_KEY>", oauth_token="<TRELLO_TOKEN>"
```

Trello's [authorization guide](https://developer.atlassian.com/cloud/trello/guides/rest-api/authorization/) documents this header for REST requests. It does not mention multipart uploads. That `add_card_attachment` sends the header is covered by a test with a mocked HTTP layer, but nobody has checked yet that Trello accepts it on that endpoint. The server never downloads attachments. Upload attachment URLs that Trello returns need the same header to download.
