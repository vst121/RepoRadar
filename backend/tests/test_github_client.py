import httpx
import pytest

from app.config import Settings
from app.github import (
    GitHubAPIError,
    GitHubAuthorizationError,
    GitHubClient,
    GitHubNetworkError,
    GitHubPaginationLimitError,
    GitHubRateLimitError,
)

API_URL = "https://api.github.test/"


def make_client(
    transport: httpx.AsyncBaseTransport,
    *,
    max_pages: int = 10,
    token: str | None = None,
) -> tuple[GitHubClient, httpx.AsyncClient]:
    http_client = httpx.AsyncClient(
        base_url=API_URL,
        transport=transport,
        timeout=1,
    )
    settings = Settings(
        github_api_url=API_URL,
        github_token=token,
        github_max_pages=max_pages,
    )
    return GitHubClient(settings, client=http_client), http_client


@pytest.mark.asyncio
async def test_paginated_request_follows_next_link_and_keeps_query_params() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if request.url.params.get("page") == "1":
            return httpx.Response(
                200,
                json=[{"id": 1}],
                headers={"Link": f'<{API_URL}repos?page=2&per_page=100>; rel="next"'},
            )
        return httpx.Response(200, json=[{"id": 2}])

    client, http_client = make_client(httpx.MockTransport(handler))
    try:
        result = await client.get_paginated("/repos", params={"type": "owner"})
    finally:
        await http_client.aclose()

    assert result == [{"id": 1}, {"id": 2}]
    assert len(requests) == 2
    assert requests[0].url.params["type"] == "owner"
    assert requests[1].url.params["page"] == "2"


@pytest.mark.asyncio
async def test_pagination_limit_is_reported_instead_of_returning_partial_data() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        page = request.url.params.get("page", "1")
        return httpx.Response(
            200,
            json=[{"page": page}],
            headers={"Link": f'<{API_URL}repos?page=2>; rel="next"'},
        )

    client, http_client = make_client(httpx.MockTransport(handler), max_pages=1)
    try:
        with pytest.raises(GitHubPaginationLimitError):
            await client.get_paginated("/repos")
    finally:
        await http_client.aclose()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status", "headers", "message", "error"),
    [
        (401, {}, "Bad credentials", GitHubAuthorizationError),
        (403, {"X-RateLimit-Remaining": "0"}, "API rate limit exceeded", GitHubRateLimitError),
        (500, {}, "Server error", GitHubAPIError),
    ],
)
async def test_api_errors_are_classified_without_returning_error_payloads(
    status: int,
    headers: dict[str, str],
    message: str,
    error: type[Exception],
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, json={"message": message}, headers=headers)

    client, http_client = make_client(httpx.MockTransport(handler))
    try:
        with pytest.raises(error) as raised:
            await client.get_json("/repos/example/project")
    finally:
        await http_client.aclose()

    assert str(raised.value) == message
    if isinstance(raised.value, GitHubAPIError):
        assert raised.value.status_code == status


@pytest.mark.asyncio
async def test_network_failure_does_not_expose_transport_details() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("private connection detail", request=request)

    client, http_client = make_client(httpx.MockTransport(handler))
    try:
        with pytest.raises(GitHubNetworkError, match="Unable to reach the GitHub API") as raised:
            await client.get_json("/repos/example/project")
    finally:
        await http_client.aclose()

    assert "private connection detail" not in str(raised.value)


@pytest.mark.asyncio
async def test_pagination_link_from_another_origin_is_rejected() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json=[{"id": 1}],
            headers={"Link": "<https://attacker.example/collect>; rel=\"next\""},
        )

    client, http_client = make_client(httpx.MockTransport(handler))
    try:
        with pytest.raises(GitHubAPIError, match="invalid pagination link"):
            await client.get_paginated("/repos")
    finally:
        await http_client.aclose()


@pytest.mark.asyncio
async def test_authorization_header_is_added_only_when_token_is_configured() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={})

    client, http_client = make_client(httpx.MockTransport(handler), token="test-token")
    try:
        assert await client.get_json("/rate_limit") == {}
        assert client._client.headers["Authorization"] == "Bearer test-token"
    finally:
        await http_client.aclose()


@pytest.mark.asyncio
async def test_error_with_non_object_body_uses_a_safe_default_message() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(502, json=["unexpected response"])

    client, http_client = make_client(httpx.MockTransport(handler))
    try:
        with pytest.raises(GitHubAPIError, match="GitHub API request failed"):
            await client.get_json("/repos/example/project")
    finally:
        await http_client.aclose()
