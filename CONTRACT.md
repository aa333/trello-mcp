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
| `create_board` | Create a board | `name: string`, `description?: string = ""`, `default_lists?: boolean = true` | false | no |
| `delete_board` | Delete a board permanently | `board_id: string` | true | yes |
| `create_list` | Create a list on a board | `board_id: string`, `name: string`, `position?: string = "bottom"` | false | no |
| `create_card` | Create a card in a list | `list_id: string`, `name: string`, `description?: string = ""`, `position?: string = "bottom"`, `due?: string \| null`, `label_ids?: string[] \| null`, `member_ids?: string[] \| null` | false | no |
| `update_card` | Update card fields | `card_id: string`, and optional, all `null` by default: `name: string`, `description: string`, `closed: boolean`, `list_id: string`, `board_id: string`, `position: string`, `due: string`, `due_complete: boolean`, `label_ids: string[]`, `member_ids: string[]` | false | no |
| `move_card` | Move a card to a list, optionally on another board | `card_id: string`, `list_id: string`, `board_id?: string \| null` | false | no |
| `archive_card` | Archive (close) a card; reversible | `card_id: string` | false | no |
| `add_card_comment` | Comment on a card | `card_id: string`, `text: string` | false | no |
| `add_card_attachment` | Upload a file from the server's disk to a card | `card_id: string`, `file_path: string`, `name?: string \| null` | false | no |
| `add_card_url_attachment` | Attach a URL to a card | `card_id: string`, `url: string`, `name?: string \| null` | false | no |
| `delete_card_attachment` | Delete an attachment | `card_id: string`, `attachment_id: string` | true | yes |
| `create_label` | Create a label on a board | `board_id: string`, `name: string`, `color?: string = "blue"` | false | no |
| `create_checklist` | Create a checklist on a card | `card_id: string`, `name: string` | false | no |
| `add_checklist_item` | Add an item to a checklist | `checklist_id: string`, `name: string`, `checked?: boolean = false` | false | no |

Destructive means permanently deleting a whole entity. Edits are not destructive, even when they empty a field: archiving, moving a card to another board, and replacing or clearing description, due date, labels or members.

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

Every failure of a Trello request, including network errors and timeouts, gives a result with `isError: true`. `structuredContent` holds the error object, and the text content says the same in one readable paragraph.

```json
{
  "errorCategory": "NOT_FOUND",
  "isRetryable": false,
  "message": "Card Xk3pQ9aB not found",
  "attemptedQuery": "update_card card_id=Xk3pQ9aB name=Fix login",
  "suggestedAlternative": "The ID may be wrong, or the entity deleted or not visible to this token. Find it with search_trello by name.",
  "changeApplied": "no",
  "statusCode": 404,
  "retryAfter": null
}
```

| Field | Type | Meaning |
|---|---|---|
| `errorCategory` | string | One of the categories below. |
| `isRetryable` | boolean | The same call, unchanged, may succeed later. Corrected arguments can work even when this is `false`. |
| `message` | string | What went wrong. May include up to 200 characters of Trello's response body, never credentials. |
| `attemptedQuery` | string | The tool and its non-null arguments, each value cut to 60 characters. |
| `suggestedAlternative` | string \| null | A next step or another tool to use. |
| `changeApplied` | `"no"` \| `"unknown"` | Write tools only; absent on read tools. `"no"`: Trello answered with a 4xx error, or the request never left. `"unknown"`: the write may have gone through (a 5xx, a timeout after connecting, a dropped connection); check the entity before retrying. |
| `statusCode` | integer \| null | Trello's HTTP status, or `null` when there was no response. |
| `retryAfter` | integer \| null | Seconds from Trello's `Retry-After` header on 429, else `null`. |

| `errorCategory` | Cause | `isRetryable` |
|---|---|---|
| `AUTH` | 401: key or token rejected. The server owner must renew them. | false |
| `PERMISSION_DENIED` | 403: the token has no access to the board or card. | false |
| `NOT_FOUND` | 404: wrong ID, deleted, or not visible to the token. | false |
| `VALIDATION_ERROR` | 400 or 422: Trello rejected an argument. | false |
| `RATE_LIMIT` | 429: about 100 requests per 10 seconds per token. Wait `retryAfter` seconds when set. | true |
| `SERVER_ERROR` | 5xx, or a success response that is not JSON. On write tools `changeApplied` is `"unknown"`. | true |
| `TIMEOUT` | No answer in time: 30 s per request, 60 s for uploads. | true |
| `NETWORK` | Connection refused, dropped or broken. | true |
| `UNKNOWN` | Any other failure, such as another HTTP status or a missing file for `add_card_attachment`. `message` names the exception type. | false |

### Failures outside this shape

These results have `isError: true`, a text message and no `structuredContent`:

- Arguments that fail schema validation (a missing required argument, a wrong type): text `Error executing tool <name>: ...`. FastMCP checks them before the tool runs.
- A call to a hidden or unknown tool: text `Unknown tool: <name>`.

## Authentication

Every request sends the credentials in a header, never in the URL:

```
Authorization: OAuth oauth_consumer_key="<TRELLO_API_KEY>", oauth_token="<TRELLO_TOKEN>"
```

Trello's [authorization guide](https://developer.atlassian.com/cloud/trello/guides/rest-api/authorization/) documents this header for REST requests. It does not mention multipart uploads. That `add_card_attachment` sends the header is covered by a test with a mocked HTTP layer, but nobody has checked yet that Trello accepts it on that endpoint. The server never downloads attachments. Upload attachment URLs that Trello returns need the same header to download.
