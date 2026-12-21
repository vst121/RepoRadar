import asyncio
from collections.abc import Awaitable, Callable
from typing import Any

from app.github import (
    GitHubAPIError,
    GitHubClient,
    GitHubNetworkError,
    GitHubRateLimitError,
)
from app.models import (
    Commit,
    Contributor,
    GitHubUser,
    Issue,
    PullRequest,
    Release,
    Repository,
    RepositoryDashboard,
    RepositoryPage,
    WorkflowRun,
)

_REPOSITORY_SORTS = {"updated", "name"}


class GitHubService:
    def __init__(self, client: GitHubClient) -> None:
        self._client = client

    async def list_repositories(
        self,
        owner: str,
        *,
        page: int,
        per_page: int,
        sort: str,
        direction: str,
        archived: bool | None,
    ) -> RepositoryPage:
        if sort not in _REPOSITORY_SORTS:
            raise ValueError(f"Unsupported repository sort: {sort}")

        owner_data = await self._client.get_json(f"/users/{owner}")
        owner_profile = GitHubUser.model_validate(owner_data)
        is_organization = owner_profile.type == "Organization"
        repository_path = (
            f"/orgs/{owner}/repos" if is_organization else f"/users/{owner}/repos"
        )
        page_data = await self._client.get_page(
            repository_path,
            page=page,
            per_page=per_page,
            params={
                "type": "public" if is_organization else "owner",
                "sort": "full_name" if sort == "name" else sort,
                "direction": direction,
            },
        )
        repositories = [Repository.model_validate(item) for item in page_data.items]
        if archived is not None:
            repositories = [item for item in repositories if item.archived is archived]

        return RepositoryPage(
            items=repositories,
            page=page,
            per_page=per_page,
            has_next=page_data.has_next,
        )

    async def get_repository_dashboard(self, owner: str, repository: str) -> RepositoryDashboard:
        prefix = f"/repos/{owner}/{repository}"
        repository_data = await self._client.get_json(prefix)
        repo = Repository.model_validate(repository_data)

        sections: dict[str, Callable[[], Awaitable[Any]]] = {
            "contributors": lambda: self._contributors(prefix),
            "commits": lambda: self._commits(prefix),
            "releases": lambda: self._releases(prefix),
            "open_issues": lambda: self._issues(prefix, "open"),
            "closed_issues": lambda: self._issues(prefix, "closed"),
            "open_pull_requests": lambda: self._pull_requests(prefix, "open"),
            "merged_pull_requests": lambda: self._pull_requests(prefix, "closed", merged=True),
            "workflow_runs": lambda: self._workflow_runs(prefix),
        }
        section_results = await asyncio.gather(
            *(load() for load in sections.values()),
            return_exceptions=True,
        )
        available: dict[str, Any] = {}
        unavailable: list[str] = []
        for section_name, result in zip(sections, section_results, strict=True):
            if isinstance(result, GitHubRateLimitError):
                raise result
            if isinstance(result, (GitHubAPIError, GitHubNetworkError)):
                unavailable.append(section_name)
            elif isinstance(result, BaseException):
                raise result
            else:
                available[section_name] = result

        releases: list[Release] = available.get("releases", [])
        return RepositoryDashboard(
            repository=repo,
            contributors=available.get("contributors", []),
            commits=available.get("commits", []),
            latest_release=releases[0] if releases else None,
            releases=releases,
            open_issues=available.get("open_issues", []),
            closed_issues=available.get("closed_issues", []),
            open_pull_requests=available.get("open_pull_requests", []),
            merged_pull_requests=available.get("merged_pull_requests", []),
            workflow_runs=available.get("workflow_runs", []),
            unavailable_sections=unavailable,
        )

    async def _contributors(self, prefix: str) -> list[Contributor]:
        page = await self._client.get_page(f"{prefix}/contributors", per_page=10)
        return [Contributor.model_validate(item) for item in page.items]

    async def _commits(self, prefix: str) -> list[Commit]:
        page = await self._client.get_page(f"{prefix}/commits", per_page=10)
        return [Commit.model_validate(item) for item in page.items]

    async def _releases(self, prefix: str) -> list[Release]:
        page = await self._client.get_page(f"{prefix}/releases", per_page=5)
        return [Release.model_validate(item) for item in page.items]

    async def _issues(self, prefix: str, state: str) -> list[Issue]:
        page = await self._client.get_page(
            f"{prefix}/issues",
            per_page=10,
            params={"state": state, "sort": "updated", "direction": "desc"},
        )
        if any(not isinstance(item, dict) for item in page.items):
            raise GitHubAPIError("GitHub returned an unexpected issue response.", status_code=502)
        return [
            Issue.model_validate(item)
            for item in page.items
            if "pull_request" not in item
        ]

    async def _pull_requests(
        self,
        prefix: str,
        state: str,
        *,
        merged: bool = False,
    ) -> list[PullRequest]:
        page = await self._client.get_page(
            f"{prefix}/pulls",
            per_page=10,
            params={"state": state, "sort": "updated", "direction": "desc"},
        )
        if any(not isinstance(item, dict) for item in page.items):
            raise GitHubAPIError(
                "GitHub returned an unexpected pull request response.",
                status_code=502,
            )
        return [
            PullRequest.model_validate(item)
            for item in page.items
            if not merged or item.get("merged_at") is not None
        ]

    async def _workflow_runs(self, prefix: str) -> list[WorkflowRun]:
        payload = await self._client.get_json(
            f"{prefix}/actions/runs",
            params={"per_page": 10},
        )
        if not isinstance(payload, dict) or not isinstance(payload.get("workflow_runs"), list):
            raise GitHubAPIError(
                "GitHub returned an unexpected workflow response.",
                status_code=502,
            )
        return [WorkflowRun.model_validate(item) for item in payload["workflow_runs"]]
