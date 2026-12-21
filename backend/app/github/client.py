import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, NoReturn
from urllib.parse import urlparse

import httpx

from app.config import Settings
from app.github.errors import (
    GitHubAPIError,
    GitHubAuthorizationError,
    GitHubNetworkError,
    GitHubPaginationLimitError,
    GitHubRateLimitError,
)

_NEXT_LINK_PATTERN = re.compile(r'<([^>]+)>\s*;\s*rel="next"')


@dataclass(frozen=True)
class GitHubPage:
    items: list[Any]
    next_url: str | None

    @property
    def has_next(self) -> bool:
        return self.next_url is not None


class GitHubClient:
    def __init__(
        self,
        settings: Settings,
        *,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "RepoRadar",
        }
        if settings.github_token:
            headers["Authorization"] = f"Bearer {settings.github_token}"

        self._base_url = str(settings.github_api_url).rstrip("/")
        self._allowed_origin = urlparse(self._base_url)
        self._client = client or httpx.AsyncClient(
            base_url=self._base_url,
            headers=headers,
            timeout=settings.github_timeout_seconds,
        )
        if client is not None:
            self._client.headers.update(headers)
        self._owns_client = client is None
        self._max_pages = settings.github_max_pages

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def get_json(
        self,
        path: str,
        *,
        params: Mapping[str, str | int] | None = None,
    ) -> Any:
        try:
            response = await self._client.get(path, params=params)
        except httpx.RequestError as exc:
            raise GitHubNetworkError("Unable to reach the GitHub API.") from exc

        if response.is_error:
            self._raise_api_error(response)

        try:
            return response.json()
        except ValueError as exc:
            raise GitHubAPIError(
                "GitHub returned an invalid response.",
                status_code=response.status_code,
            ) from exc

    async def get_paginated(
        self,
        path: str,
        *,
        params: Mapping[str, str | int] | None = None,
        per_page: int = 100,
    ) -> list[Any]:
        if not 1 <= per_page <= 100:
            raise ValueError("per_page must be between 1 and 100.")

        results: list[Any] = []
        current_path = path

        for page_number in range(1, self._max_pages + 1):
            if page_number == 1:
                page = await self.get_page(
                    current_path,
                    page=page_number,
                    per_page=per_page,
                    params=params,
                )
            else:
                page = await self._get_page_at(current_path)
            results.extend(page.items)
            if page.next_url is None:
                return results
            current_path = page.next_url

        raise GitHubPaginationLimitError(
            f"GitHub pagination exceeded the configured limit of {self._max_pages} pages."
        )

    async def get_page(
        self,
        path: str,
        *,
        page: int = 1,
        per_page: int = 100,
        params: Mapping[str, str | int] | None = None,
    ) -> GitHubPage:
        if page < 1:
            raise ValueError("page must be a positive integer.")
        if not 1 <= per_page <= 100:
            raise ValueError("per_page must be between 1 and 100.")
        request_params = dict(params or {})
        request_params.update({"per_page": per_page, "page": page})
        return await self._get_page_at(path, params=request_params)

    async def _get_page_at(
        self,
        path: str,
        *,
        params: Mapping[str, str | int] | None = None,
    ) -> GitHubPage:
        try:
            response = await self._client.get(path, params=params)
        except httpx.RequestError as exc:
            raise GitHubNetworkError("Unable to reach the GitHub API.") from exc

        if response.is_error:
            self._raise_api_error(response)

        try:
            items = response.json()
        except ValueError as exc:
            raise GitHubAPIError(
                "GitHub returned an invalid response.",
                status_code=response.status_code,
            ) from exc
        if not isinstance(items, list):
            raise GitHubAPIError(
                "GitHub returned an unexpected paginated response.",
                status_code=response.status_code,
            )
        next_url = self._next_url(response.headers.get("Link", ""))
        if next_url is not None:
            next_url = self._validated_next_path(next_url)
        return GitHubPage(items=items, next_url=next_url)

    def _validated_next_path(self, next_url: str) -> str:
        parsed = urlparse(next_url)
        if (parsed.scheme, parsed.netloc) != (
            self._allowed_origin.scheme,
            self._allowed_origin.netloc,
        ):
            raise GitHubAPIError(
                "GitHub returned an invalid pagination link.",
                status_code=502,
            )
        return parsed.path + (f"?{parsed.query}" if parsed.query else "")

    @staticmethod
    def _next_url(link_header: str) -> str | None:
        match = _NEXT_LINK_PATTERN.search(link_header)
        return match.group(1) if match else None

    @staticmethod
    def _raise_api_error(response: httpx.Response) -> NoReturn:
        try:
            payload = response.json()
        except ValueError:
            payload = {}
        if not isinstance(payload, dict):
            payload = {}
        message = payload.get("message", "GitHub API request failed.")
        if not isinstance(message, str):
            message = "GitHub API request failed."
        kwargs = {
            "status_code": response.status_code,
            "retry_after": response.headers.get("Retry-After"),
            "rate_limit_reset": response.headers.get("X-RateLimit-Reset"),
        }
        rate_limited = response.headers.get("X-RateLimit-Remaining") == "0" or (
            response.status_code == 403 and "rate limit" in message.lower()
        )
        if rate_limited:
            raise GitHubRateLimitError(message, **kwargs)
        if response.status_code in (401, 403):
            raise GitHubAuthorizationError(message, **kwargs)
        raise GitHubAPIError(message, **kwargs)
