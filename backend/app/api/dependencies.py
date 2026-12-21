from fastapi import Request

from app.github import GitHubClient


def get_github_client(request: Request) -> GitHubClient:
    return request.app.state.github_client
