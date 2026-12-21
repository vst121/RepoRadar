from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Path, Query

from app.api.dependencies import get_github_client
from app.github import GitHubClient
from app.models import RepositoryDashboard, RepositoryPage
from app.services.github_service import GitHubService

router = APIRouter(prefix="/api/v1")
GitHubClientDependency = Annotated[GitHubClient, Depends(get_github_client)]


@router.get("/owners/{owner}/repositories", response_model=RepositoryPage)
async def list_owner_repositories(
    owner: Annotated[str, Path(min_length=1, max_length=39, pattern=r"^[A-Za-z0-9-]+$")],
    client: GitHubClientDependency,
    page: Annotated[int, Query(ge=1)] = 1,
    per_page: Annotated[int, Query(ge=1, le=100)] = 30,
    sort: Literal["updated", "name"] = "updated",
    direction: Literal["asc", "desc"] = "desc",
    archived: bool | None = None,
) -> RepositoryPage:
    service = GitHubService(client)
    return await service.list_repositories(
        owner,
        page=page,
        per_page=per_page,
        sort=sort,
        direction=direction,
        archived=archived,
    )


@router.get(
    "/repositories/{owner}/{repository}",
    response_model=RepositoryDashboard,
)
async def get_repository_dashboard(
    owner: Annotated[str, Path(min_length=1, max_length=39, pattern=r"^[A-Za-z0-9-]+$")],
    repository: Annotated[
        str,
        Path(
            min_length=1,
            max_length=100,
            pattern=r"^[A-Za-z0-9._-]+$",
        ),
    ],
    client: GitHubClientDependency,
) -> RepositoryDashboard:
    service = GitHubService(client)
    return await service.get_repository_dashboard(owner, repository)
