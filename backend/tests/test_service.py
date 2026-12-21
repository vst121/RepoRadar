import httpx
import pytest

from app.config import Settings
from app.github import GitHubClient, GitHubRateLimitError
from app.services.github_service import GitHubService

API_URL = "https://api.github.test/"
REPOSITORY = {
    "id": 1,
    "name": "radar",
    "full_name": "octo/radar",
    "html_url": "https://github.com/octo/radar",
    "description": "Repository dashboard",
    "language": "Python",
    "stargazers_count": 5,
    "forks_count": 2,
    "open_issues_count": 1,
    "updated_at": "2026-01-01T12:00:00Z",
    "archived": False,
    "default_branch": "main",
    "private": False,
    "owner": {
        "login": "octo",
        "html_url": "https://github.com/octo",
    },
}


@pytest.mark.asyncio
async def test_owner_repository_listing_uses_org_route_and_sorts_requested_page() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if request.url.path == "/users/octo":
            return httpx.Response(
                200,
                json={
                    "login": "octo",
                    "type": "Organization",
                    "html_url": "https://github.com/octo",
                },
            )
        return httpx.Response(
            200,
            json=[
                {**REPOSITORY, "id": 1, "stargazers_count": 2},
                {**REPOSITORY, "id": 2, "stargazers_count": 9, "archived": True},
            ],
            headers={"Link": f'<{API_URL}orgs/octo/repos?page=2>; rel="next"'},
        )

    settings = Settings(github_api_url=API_URL)
    http_client = httpx.AsyncClient(base_url=API_URL, transport=httpx.MockTransport(handler))
    github = GitHubClient(settings, client=http_client)
    try:
        result = await GitHubService(github).list_repositories(
            "octo",
            page=1,
            per_page=30,
            sort="name",
            direction="asc",
            archived=False,
        )
    finally:
        await http_client.aclose()

    assert [repository.id for repository in result.items] == [1]
    assert result.has_next is True
    assert [request.url.path for request in requests] == [
        "/users/octo",
        "/orgs/octo/repos",
    ]
    assert requests[1].url.params["type"] == "public"
    assert requests[1].url.params["sort"] == "full_name"


@pytest.mark.asyncio
async def test_dashboard_excludes_pull_requests_from_issue_lists_and_marks_missing_data() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/repos/octo/radar":
            return httpx.Response(200, json=REPOSITORY)
        if path.endswith("/contributors"):
            return httpx.Response(
                403,
                json={"message": "Resource not accessible by integration"},
            )
        if path.endswith("/issues"):
            if request.url.params.get("state") == "open":
                return httpx.Response(
                    200,
                    json=[
                        {
                            "number": 1,
                            "title": "Issue",
                            "state": "open",
                            "html_url": "https://github.com/octo/radar/issues/1",
                            "created_at": "2026-01-01T12:00:00Z",
                            "updated_at": "2026-01-02T12:00:00Z",
                        },
                        {
                            "number": 2,
                            "title": "Pull request",
                            "state": "open",
                            "html_url": "https://github.com/octo/radar/pull/2",
                            "created_at": "2026-01-01T12:00:00Z",
                            "updated_at": "2026-01-02T12:00:00Z",
                            "pull_request": {"url": "https://api.github.com/repos/octo/radar/pulls/2"},
                        },
                    ],
                )
            return httpx.Response(200, json=[])
        if path.endswith("/actions/runs"):
            return httpx.Response(
                403,
                json={"message": "Actions data requires authentication"},
            )
        return httpx.Response(200, json=[])

    settings = Settings(github_api_url=API_URL)
    http_client = httpx.AsyncClient(base_url=API_URL, transport=httpx.MockTransport(handler))
    github = GitHubClient(settings, client=http_client)
    try:
        dashboard = await GitHubService(github).get_repository_dashboard("octo", "radar")
    finally:
        await http_client.aclose()

    assert [issue.number for issue in dashboard.open_issues] == [1]
    assert dashboard.workflow_runs == []
    assert set(dashboard.unavailable_sections) == {"contributors", "workflow_runs"}


@pytest.mark.asyncio
async def test_dashboard_does_not_hide_rate_limits_as_unavailable_sections() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/repos/octo/radar":
            return httpx.Response(200, json=REPOSITORY)
        if request.url.path.endswith("/actions/runs"):
            return httpx.Response(
                403,
                json={"message": "API rate limit exceeded"},
                headers={"X-RateLimit-Remaining": "0"},
            )
        return httpx.Response(200, json=[])

    settings = Settings(github_api_url=API_URL)
    http_client = httpx.AsyncClient(base_url=API_URL, transport=httpx.MockTransport(handler))
    github = GitHubClient(settings, client=http_client)
    try:
        with pytest.raises(GitHubRateLimitError):
            await GitHubService(github).get_repository_dashboard("octo", "radar")
    finally:
        await http_client.aclose()
