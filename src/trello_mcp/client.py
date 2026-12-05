from typing import Any

import httpx

from trello_mcp.config import get_config
from trello_mcp.exceptions import (
    TrelloAuthError,
    TrelloError,
    TrelloNotFoundError,
    TrelloRateLimitError,
)


class TrelloClient:
    # TODO: rate-limit awareness. Trello allows ~100 req/10 s per token and has no batch
    # writes (GET /batch only). Each write also sends 1-2 entity-detail GETs. Plan: state
    # the limit in write-tool descriptions, queue/throttle requests in-process, cache
    # board/list names for entity details, reuse one AsyncClient.
    def __init__(self) -> None:
        config = get_config()
        self._base_url = config.base_url
        self._headers = {
            "Authorization": (
                f'OAuth oauth_consumer_key="{config.api_key}", '
                f'oauth_token="{config.token}"'
            )
        }

    def _url(self, endpoint: str) -> str:
        return f"{self._base_url}/{endpoint.lstrip('/')}"

    async def _send(self, method: str, endpoint: str, timeout: float = 30.0, **kwargs: Any) -> Any:
        try:
            async with httpx.AsyncClient(timeout=timeout, headers=self._headers) as http:
                resp = await http.request(method, self._url(endpoint), **kwargs)
        except httpx.TransportError as exc:
            raise _transport_error(exc, method) from exc
        return _handle_response(resp, method)

    async def get(self, endpoint: str, params: dict[str, Any] | None = None) -> Any:
        return await self._send("GET", endpoint, params=params)

    async def post(
        self,
        endpoint: str,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
    ) -> Any:
        return await self._send("POST", endpoint, params=params, json=json)

    async def put(
        self,
        endpoint: str,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
    ) -> Any:
        return await self._send("PUT", endpoint, params=params, json=json)

    async def post_multipart(
        self,
        endpoint: str,
        params: dict[str, Any] | None = None,
        files: dict[str, Any] | None = None,
    ) -> Any:
        return await self._send("POST", endpoint, timeout=60.0, params=params, files=files)

    async def delete(self, endpoint: str, params: dict[str, Any] | None = None) -> Any:
        return await self._send("DELETE", endpoint, params=params)


_RETRY_LATER = "Retry later."
_CHECK_FIRST = "The request may have reached Trello: check the entity before retrying the write."


def _target(url: httpx.URL) -> str:
    """Name the last `collection/id` pair of a Trello path, e.g. `Card abc123`."""
    parts = [p for p in url.path.split("/") if p][1:]  # drops the API version
    if len(parts) < 2:
        return "Resource"
    i = (len(parts) // 2 - 1) * 2
    collection = parts[i].removesuffix("s")
    return f"{collection[:1].upper()}{collection[1:]} {parts[i + 1]}"


def _retry_after(resp: httpx.Response) -> int | None:
    value = resp.headers.get("Retry-After", "")
    return int(value) if value.isdigit() else None


def _handle_response(resp: httpx.Response, method: str) -> Any:
    code = resp.status_code
    detail = resp.text[:200] if resp.text else f"HTTP {code}"
    if code == 401:
        # NOTE: Trello's body is left out, so nothing about the credentials gets echoed.
        raise TrelloAuthError(
            "Trello rejected the API key or token",
            code,
            category="AUTH",
            suggestion="The server owner must renew TRELLO_API_KEY and TRELLO_TOKEN. Don't retry.",
        )
    if code == 403:
        raise TrelloError(
            f"Trello denied access: {detail}",
            code,
            category="PERMISSION_DENIED",
            suggestion="The token has no access to this board or card. Pick one the user can access.",
        )
    if code == 404:
        target = _target(resp.url)
        raise TrelloNotFoundError(
            f"{target} not found",
            code,
            category="NOT_FOUND",
            suggestion=(
                "The ID may be wrong, or the entity deleted or not visible to this token. "
                "Find it with search_trello by name."
            ),
        )
    if code in (400, 422):
        raise TrelloError(
            f"Trello rejected the request: {detail}",
            code,
            category="VALIDATION_ERROR",
            suggestion="Fix the argument the message names and call again.",
        )
    if code == 429:
        retry_after = _retry_after(resp)
        wait = f"{retry_after} seconds" if retry_after else "a few seconds"
        raise TrelloRateLimitError(
            "Rate limited by Trello",
            code,
            category="RATE_LIMIT",
            retryable=True,
            retry_after=retry_after,
            suggestion=f"Wait {wait}, then retry. Trello allows about 100 requests per 10 seconds per token.",
        )
    if code >= 500:
        # NOTE: A write may have gone through before the failure, e.g. behind a 502 or 504.
        write = method != "GET"
        raise TrelloError(
            f"Trello server error: {detail}",
            code,
            category="SERVER_ERROR",
            retryable=True,
            change_applied="unknown" if write else "no",
            suggestion=_CHECK_FIRST if write else _RETRY_LATER,
        )
    if code >= 400:
        raise TrelloError(f"Trello API error: {detail}", code)
    try:
        return resp.json()
    except ValueError as exc:
        raise TrelloError(
            "Trello returned a response that is not JSON",
            code,
            category="SERVER_ERROR",
            retryable=True,
            change_applied="unknown",
            suggestion=_CHECK_FIRST if method != "GET" else _RETRY_LATER,
        ) from exc


def _transport_error(exc: httpx.TransportError, method: str) -> TrelloError:
    # NOTE: A failed connect means the request never left; any later failure may have reached Trello.
    never_sent = isinstance(exc, (httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout))
    change = "no" if never_sent else "unknown"
    suggestion = _CHECK_FIRST if change == "unknown" and method != "GET" else _RETRY_LATER
    if isinstance(exc, httpx.TimeoutException):
        stage = "connecting to" if never_sent else "waiting for"
        message, category = f"Timed out {stage} Trello", "TIMEOUT"
    else:
        message, category = f"Network error talking to Trello: {type(exc).__name__}", "NETWORK"
    return TrelloError(
        message, category=category, retryable=True, change_applied=change, suggestion=suggestion
    )
