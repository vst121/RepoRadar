import pytest
from pydantic import ValidationError

from app.models import Repository


def test_repository_model_rejects_malformed_github_data() -> None:
    with pytest.raises(ValidationError):
        Repository.model_validate(
            {
                "id": "not-an-integer",
                "name": "radar",
                "full_name": "octo/radar",
                "html_url": "not a URL",
                "stargazers_count": "many",
            }
        )


def test_repository_model_ignores_unmodeled_github_fields() -> None:
    repository = Repository.model_validate(
        {
            "id": 1,
            "name": "radar",
            "full_name": "octo/radar",
            "html_url": "https://github.com/octo/radar",
            "stargazers_count": 0,
            "forks_count": 0,
            "open_issues_count": 0,
            "updated_at": "2026-01-01T00:00:00Z",
            "archived": False,
            "unmodeled_github_field": "ignored",
        }
    )

    assert repository.full_name == "octo/radar"
    assert not hasattr(repository, "unmodeled_github_field")
