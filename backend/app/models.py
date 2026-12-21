from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class GitHubModel(BaseModel):
    model_config = ConfigDict(extra="ignore")


class GitHubUser(GitHubModel):
    login: str
    avatar_url: HttpUrl | None = None
    html_url: HttpUrl
    type: str | None = None


class Repository(GitHubModel):
    id: int
    name: str
    full_name: str
    description: str | None = None
    html_url: HttpUrl
    language: str | None = None
    stargazers_count: int
    forks_count: int
    open_issues_count: int
    updated_at: datetime
    archived: bool
    default_branch: str | None = None
    private: bool = False
    owner: GitHubUser | None = None


class CommitIdentity(GitHubModel):
    name: str | None = None
    email: str | None = None
    date: datetime | None = None


class CommitDetails(GitHubModel):
    message: str
    author: CommitIdentity | None = None


class Commit(GitHubModel):
    sha: str
    html_url: HttpUrl
    commit: CommitDetails
    author: GitHubUser | None = None


class Label(GitHubModel):
    name: str
    color: str | None = None


class Issue(GitHubModel):
    number: int
    title: str
    state: str
    html_url: HttpUrl
    created_at: datetime
    updated_at: datetime
    closed_at: datetime | None = None
    labels: list[Label] = Field(default_factory=list)
    assignees: list[GitHubUser] = Field(default_factory=list)
    user: GitHubUser | None = None


class PullRequest(Issue):
    merged_at: datetime | None = None
    draft: bool = False
    requested_reviewers: list[GitHubUser] = Field(default_factory=list)


class Release(GitHubModel):
    id: int
    tag_name: str
    name: str | None = None
    html_url: HttpUrl
    body: str | None = None
    published_at: datetime | None = None
    draft: bool = False
    prerelease: bool = False


class WorkflowRun(GitHubModel):
    id: int
    name: str | None = None
    display_title: str | None = None
    status: str
    conclusion: str | None = None
    head_branch: str
    html_url: HttpUrl
    created_at: datetime
    updated_at: datetime
    run_started_at: datetime | None = None
    workflow_id: int | None = None


class Contributor(GitHubModel):
    login: str | None = None
    avatar_url: HttpUrl | None = None
    html_url: HttpUrl | None = None
    contributions: int


class RepositoryPage(BaseModel):
    items: list[Repository]
    page: int
    per_page: int
    has_next: bool


class RepositoryDashboard(BaseModel):
    repository: Repository
    contributors: list[Contributor]
    commits: list[Commit]
    latest_release: Release | None
    releases: list[Release]
    open_issues: list[Issue]
    closed_issues: list[Issue]
    open_pull_requests: list[PullRequest]
    merged_pull_requests: list[PullRequest]
    workflow_runs: list[WorkflowRun]
    unavailable_sections: list[str]
