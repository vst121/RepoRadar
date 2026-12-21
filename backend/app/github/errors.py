class GitHubAPIError(Exception):
    def __init__(
        self,
        message: str,
        *,
        status_code: int,
        retry_after: str | None = None,
        rate_limit_reset: str | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.retry_after = retry_after
        self.rate_limit_reset = rate_limit_reset


class GitHubRateLimitError(GitHubAPIError):
    pass


class GitHubAuthorizationError(GitHubAPIError):
    pass


class GitHubNetworkError(Exception):
    pass


class GitHubPaginationLimitError(Exception):
    pass
