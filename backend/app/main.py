from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.routes import router
from app.config import Settings, get_settings
from app.github import (
    GitHubAPIError,
    GitHubAuthorizationError,
    GitHubClient,
    GitHubNetworkError,
    GitHubPaginationLimitError,
    GitHubRateLimitError,
)


def create_app(settings: Settings | None = None) -> FastAPI:
    app_settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        github_client = GitHubClient(app_settings)
        app.state.github_client = github_client
        try:
            yield
        finally:
            await github_client.aclose()

    app = FastAPI(
        title="RepoRadar API",
        description="Repository insights powered by the GitHub REST API.",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.cors_origins,
        allow_methods=["GET"],
        allow_headers=["Accept"],
    )
    app.include_router(router)

    @app.get("/health", tags=["health"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.exception_handler(GitHubRateLimitError)
    async def handle_rate_limit(
        request: Request,
        error: GitHubRateLimitError,
    ) -> JSONResponse:
        headers: dict[str, str] = {}
        if error.retry_after:
            headers["Retry-After"] = error.retry_after
        if error.rate_limit_reset:
            headers["X-RateLimit-Reset"] = error.rate_limit_reset
        return JSONResponse(
            status_code=429,
            content={"detail": "GitHub API rate limit exceeded."},
            headers=headers,
        )

    @app.exception_handler(GitHubAuthorizationError)
    async def handle_authorization_error(
        request: Request,
        error: GitHubAuthorizationError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=502,
            content={"detail": "GitHub denied access to the requested public data."},
        )

    @app.exception_handler(GitHubNetworkError)
    async def handle_network_error(
        request: Request,
        error: GitHubNetworkError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=502,
            content={"detail": "Unable to reach the GitHub API."},
        )

    @app.exception_handler(GitHubPaginationLimitError)
    async def handle_pagination_limit(
        request: Request,
        error: GitHubPaginationLimitError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=502,
            content={"detail": "GitHub returned more pages than RepoRadar can process."},
        )

    @app.exception_handler(GitHubAPIError)
    async def handle_github_api_error(
        request: Request,
        error: GitHubAPIError,
    ) -> JSONResponse:
        if error.status_code == 404:
            return JSONResponse(
                status_code=404,
                content={"detail": "GitHub resource not found."},
            )
        return JSONResponse(
            status_code=502,
            content={"detail": "GitHub API request failed."},
        )

    return app


app = create_app()
