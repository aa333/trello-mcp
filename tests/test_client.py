import pytest

from trello_mcp.client import TrelloClient
from trello_mcp.exceptions import (
    TrelloAuthError,
    TrelloError,
    TrelloNotFoundError,
    TrelloRateLimitError,
)


@pytest.mark.asyncio
async def test_get_success(httpx_mock):
    httpx_mock.add_response(json={"id": "abc123", "name": "Test"})
    client = TrelloClient()
    result = await client.get("/boards/abc123")
    assert result == {"id": "abc123", "name": "Test"}


EXPECTED_AUTH = 'OAuth oauth_consumer_key="test-key", oauth_token="test-token"'


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "call",
    [
        lambda c: c.get("/members/me", params={"fields": "id"}),
        lambda c: c.post("/cards", params={"name": "x"}),
        lambda c: c.put("/cards/c1", params={"name": "x"}),
        lambda c: c.delete("/cards/c1"),
        lambda c: c.post_multipart("/cards/c1/attachments", files={"file": ("a.txt", b"hi")}),
    ],
    ids=["get", "post", "put", "delete", "post_multipart"],
)
async def test_credentials_only_in_header(httpx_mock, call):
    httpx_mock.add_response(json={})
    await call(TrelloClient())
    request = httpx_mock.get_request()
    assert request.headers["Authorization"] == EXPECTED_AUTH
    assert "test-key" not in str(request.url)
    assert "test-token" not in str(request.url)


@pytest.mark.asyncio
async def test_error_message_has_no_credentials(httpx_mock):
    httpx_mock.add_response(status_code=404)
    with pytest.raises(TrelloNotFoundError) as exc_info:
        await TrelloClient().get("/boards/x")
    assert "test-key" not in str(exc_info.value)
    assert "test-token" not in str(exc_info.value)


@pytest.mark.asyncio
async def test_get_401(httpx_mock):
    httpx_mock.add_response(status_code=401)
    client = TrelloClient()
    with pytest.raises(TrelloAuthError):
        await client.get("/boards/x")


@pytest.mark.asyncio
async def test_get_404(httpx_mock):
    httpx_mock.add_response(status_code=404)
    client = TrelloClient()
    with pytest.raises(TrelloNotFoundError):
        await client.get("/boards/doesnotexist")


@pytest.mark.asyncio
async def test_get_429(httpx_mock):
    httpx_mock.add_response(status_code=429)
    client = TrelloClient()
    with pytest.raises(TrelloRateLimitError):
        await client.get("/boards/x")


@pytest.mark.asyncio
async def test_get_500(httpx_mock):
    httpx_mock.add_response(status_code=500, text="Internal Server Error")
    client = TrelloClient()
    with pytest.raises(TrelloError) as exc_info:
        await client.get("/boards/x")
    assert exc_info.value.status_code == 500
    assert exc_info.value.category == "SERVER_ERROR"
    assert exc_info.value.retryable is True


@pytest.mark.asyncio
async def test_post_success(httpx_mock):
    httpx_mock.add_response(json={"id": "new123"})
    client = TrelloClient()
    result = await client.post("/cards", params={"name": "Test Card"})
    assert result["id"] == "new123"


@pytest.mark.asyncio
async def test_put_success(httpx_mock):
    httpx_mock.add_response(json={"id": "card1", "name": "Updated"})
    client = TrelloClient()
    result = await client.put("/cards/card1", params={"name": "Updated"})
    assert result["name"] == "Updated"


@pytest.mark.asyncio
async def test_delete_success(httpx_mock):
    httpx_mock.add_response(json={"_value": None})
    client = TrelloClient()
    result = await client.delete("/cards/card1")
    assert result is not None
