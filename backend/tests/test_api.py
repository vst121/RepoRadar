from collections.abc import Callable

import httpx
import pytest

from app.api.dependencies import get_github_client
from app.config import Settings
from app.github import GitHubClient
from app.main import create_app

API_URL = "https://api.github.test/"
REPOSITORY = {
    "id": 1,
    "name": "radar",
    "full_name": "octo/radar",
    "html_url": "https://github.com/octo/radar",
    "description": None,
    "language": "Python",
    "stargazers_count": 5,
    "forks_count": 2,
    "open_issues_count": 1,
    "updated_at": "2026-01-01T12:00:00Z",
    "archived": False,
    "default_branch": "main",
    "private": False,
    "owner": {"login": "octo", "html_url": "https://github.com/octo"},
}


def build_test_app(handler: Callable[[httpx.Request], httpx.Response]):
    settings = Settings(github_api_url=API_URL)
    http_client = httpx.AsyncClient(
        base_url=API_URL,
        transport=httpx.MockTransport(handler),
    )
    github_client = GitHubClient(settings, client=http_client)
    app = create_app(settings)
    app.dependency_overrides[get_github_client] = lambda: github_client
    return app, http_client


async def send_request(
    app,
    method: str,
    url: str,
    *,
    headers: dict[str, str] | None = None,
) -> httpx.Response:
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        return await client.request(method, url, headers=headers)


@pytest.mark.asyncio
async def test_repository_discovery_endpoint_returns_paged_public_repositories() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/users/octo":
            return httpx.Response(
                200,
                json={
                    "login": "octo",
                    "type": "User",
                    "html_url": "https://github.com/octo",
                },
            )
        return httpx.Response(200, json=[REPOSITORY])

    app, http_client = build_test_app(handler)
    try:
        response = await send_request(app, "GET", "/api/v1/owners/octo/repositories?per_page=1")
    finally:
        await http_client.aclose()

    assert response.status_code == 200
    assert response.json()["items"][0]["full_name"] == "octo/radar"
    assert response.json()["has_next"] is False


@pytest.mark.asyncio
async def test_repository_dashboard_maps_github_not_found_to_sanitized_404() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            404,
            json={"message": "Not found; sensitive upstream details"},
        )

    app, http_client = build_test_app(handler)
    try:
        response = await send_request(app, "GET", "/api/v1/repositories/octo/missing")
    finally:
        await http_client.aclose()

    assert response.status_code == 404
    assert response.json() == {"detail": "GitHub resource not found."}


@pytest.mark.asyncio
async def test_github_rate_limit_is_returned_with_retry_headers() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            403,
            json={"message": "API rate limit exceeded"},
            headers={
                "X-RateLimit-Remaining": "0",
                "X-RateLimit-Reset": "1893456000",
                "Retry-After": "30",
            },
        )

    app, http_client = build_test_app(handler)
    try:
        response = await send_request(app, "GET", "/api/v1/repositories/octo/radar")
    finally:
        await http_client.aclose()

    assert response.status_code == 429
    assert response.json() == {"detail": "GitHub API rate limit exceeded."}
    assert response.headers["retry-after"] == "30"
    assert response.headers["x-ratelimit-reset"] == "1893456000"


@pytest.mark.asyncio
async def test_health_and_docs_routes_are_available() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        pytest.fail("Health and docs routes must not call GitHub.")

    app, http_client = build_test_app(handler)
    try:
        health_response = await send_request(app, "GET", "/health")
        docs_response = await send_request(app, "GET", "/docs")
        openapi_response = await send_request(app, "GET", "/openapi.json")
    finally:
        await http_client.aclose()

    assert health_response.status_code == 200
    assert health_response.json() == {"status": "ok"}
    assert docs_response.status_code == 200
    assert openapi_response.status_code == 200
    assert "/health" in openapi_response.json()["paths"]


@pytest.mark.asyncio
async def test_api_allows_configured_frontend_origin() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        pytest.fail("A CORS preflight must not call GitHub.")

    app, http_client = build_test_app(handler)
    try:
        response = await send_request(
            app,
            "OPTIONS",
            "/api/v1/owners/octo/repositories",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
            },
        )
    finally:
        await http_client.aclose()

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"


@pytest.mark.asyncio
async def test_api_allows_configured_production_frontend_origin() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        pytest.fail("A CORS preflight must not call GitHub.")

    settings = Settings(
        github_api_url=API_URL,
        cors_origins=["https://reporadar.example"],
    )
    http_client = httpx.AsyncClient(
        base_url=API_URL,
        transport=httpx.MockTransport(handler),
    )
    github_client = GitHubClient(settings, client=http_client)
    app = create_app(settings)
    app.dependency_overrides[get_github_client] = lambda: github_client
    try:
        response = await send_request(
            app,
            "OPTIONS",
            "/api/v1/owners/octo/repositories",
            headers={
                "Origin": "https://reporadar.example",
                "Access-Control-Request-Method": "GET",
            },
        )
    finally:
        await http_client.aclose()

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "https://reporadar.example"


@pytest.mark.parametrize("per_page", [0, 101])
@pytest.mark.asyncio
async def test_repository_discovery_rejects_invalid_page_size(per_page: int) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        pytest.fail("GitHub must not be called for invalid query parameters.")

    app, http_client = build_test_app(handler)
    try:
        response = await send_request(
            app,
            "GET",
            f"/api/v1/owners/octo/repositories?per_page={per_page}",
        )
    finally:
        await http_client.aclose()

    assert response.status_code == 422
