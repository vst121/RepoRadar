# RepoRadar

RepoRadar is a dashboard for exploring public GitHub repositories and their recent development activity. It fetches live data from the official GitHub REST API; repository and activity details are not generated or seeded.

**Live demo:** [reporadar-web.vercel.app](https://reporadar-web.vercel.app/)

## Using the app

1. Open the [live demo](https://reporadar-web.vercel.app/) or start the app locally using the instructions below.
2. Enter a GitHub username or organization name (for example, `vercel`) and select **Explore**.
3. Browse the public repositories. Sort by last update or name, filter the loaded results by language or archived status, and use **Load more repositories** to fetch another page.
4. Select a repository to load its activity dashboard.

No RepoRadar account or GitHub token is required to browse public repositories.

## Application capabilities

- Discover public repositories owned by a GitHub user or organization, with server-side paging and sorting.
- Filter the repositories currently loaded in the browser by programming language and archived status.
- Inspect repository details, including description, visibility, stars, forks, open issue count, and default branch.
- Review recent contributors, commits, releases, open and recently closed issues, open and recently merged pull requests, and GitHub Actions runs.
- See issue labels and assignees, pull request authors and requested reviewers, and workflow status or conclusion.
- Get explicit loading, empty, error, and unavailable-data states. GitHub may restrict some endpoints (especially Actions); when an optional section cannot be loaded, the dashboard marks it unavailable rather than showing it as empty.
- Use a responsive interface without an account or database. Only public repository data is supported.

## Integration architecture

```text
Browser
  -> Next.js frontend (frontend/)
  -> FastAPI backend (backend/)
  -> Official GitHub REST API
```

1. The browser UI sends requests to the FastAPI base URL configured by `NEXT_PUBLIC_API_BASE_URL`. The frontend never calls GitHub directly.
2. FastAPI validates the request, and the service layer chooses the appropriate GitHub REST endpoint.
3. The GitHub client makes asynchronous HTTP requests, validates pagination links, and maps upstream responses into RepoRadar's Pydantic models.
4. The backend returns normalized JSON to the frontend. Repository dashboard sections are fetched concurrently; optional sections that fail are identified as unavailable.

The application is stateless and has no database. The backend uses `CORS_ORIGINS` to allow the frontend's origin. An optional GitHub token is read by the backend only and is never exposed in frontend code.

### RepoRadar API

The backend exposes these endpoints (interactive documentation is available at `/docs`):

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/v1/owners/{owner}/repositories` | List a user's or organization's public repositories. |
| `GET` | `/api/v1/repositories/{owner}/{repository}` | Load repository details and its activity dashboard. |
| `GET` | `/health` | Check that the backend is responding. |

Example requests against a local backend:

```text
http://localhost:8000/api/v1/owners/vercel/repositories?page=1&per_page=30&sort=updated&direction=desc
http://localhost:8000/api/v1/repositories/vercel/next.js
```

The repository-list endpoint accepts `page` (1 or greater), `per_page` (1–100; defaults to 30), `sort` (`updated` or `name`), `direction` (`asc` or `desc`), and optional `archived` (`true` or `false`). The response includes `has_next` for pagination. Open `http://localhost:8000/docs` for the interactive OpenAPI reference.

## Technology

- Python 3.12+, FastAPI, Pydantic Settings, httpx, pytest, and uv.
- Next.js App Router, React, TypeScript, and npm.
- Docker Compose for optional local container startup; GitHub Actions CI for backend tests and frontend lint/build.

## Prerequisites

- Python 3.12 or newer.
- [uv](https://docs.astral.sh/uv/).
- Node.js 24 and npm.
- Docker Engine and the Docker Compose plugin, only if using containers.

## Local development

### Backend

```powershell
Copy-Item .env.example backend\.env
Set-Location backend
uv sync
uv run uvicorn app.main:app --reload
```

The API is available at `http://localhost:8000`; its interactive API documentation is at `http://localhost:8000/docs`.

### Frontend

In another terminal:

```powershell
Copy-Item frontend\.env.example frontend\.env.local
Set-Location frontend
npm ci
npm run dev
```

Open `http://localhost:3000`. The frontend calls the backend URL configured by `NEXT_PUBLIC_API_BASE_URL`.

### Tests and checks

```powershell
Set-Location backend
uv run pytest

Set-Location ..\frontend
npm run lint
npm run build
```

Backend tests use mocked HTTP transports and do not call GitHub.

## Environment configuration

Copy the root `.env.example` to `backend\.env` for local backend settings. Copy `frontend\.env.example` to `frontend\.env.local`; it contains only the public backend URL and no credential.

| Variable                   | Used by  | Default                     | Description                                                                                                                                                     |
| -------------------------- | -------- | --------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `GITHUB_API_URL`           | Backend  | `https://api.github.com/`   | Official REST API base URL.                                                                                                                                     |
| `GITHUB_TOKEN`             | Backend  | Empty                       | Optional server-side GitHub token to increase public API rate limits. Keep it secret; never use a `NEXT_PUBLIC_` prefix. Public access works without it.        |
| `GITHUB_TIMEOUT_SECONDS`   | Backend  | `10`                        | Per-request timeout in seconds.                                                                                                                                 |
| `GITHUB_MAX_PAGES`         | Backend  | `10`                        | Maximum pages fetched by an all-pages GitHub client request before an explicit pagination-limit error. Interactive repository listing uses page-sized requests. |
| `CORS_ORIGINS`             | Backend  | `["http://localhost:3000"]` | JSON array of allowed frontend origins. Set the deployed frontend origin explicitly.                                                                            |
| `NEXT_PUBLIC_API_BASE_URL` | Frontend | `http://localhost:8000`     | FastAPI URL used by the browser. This value is public and is embedded at frontend build time.                                                                   |

## Docker Compose

For the default local setup, copy `.env.example` to `.env` at the repository root, then run:

```powershell
docker compose up --build
```

Open `http://localhost:3000`. The API is at `http://localhost:8000`. Configure `GITHUB_TOKEN`, `CORS_ORIGINS`, or `NEXT_PUBLIC_API_BASE_URL` in the root `.env` before building when using non-default values. The backend container runs as a non-root user.

## GitHub REST API usage

RepoRadar uses GitHub's public REST API v3. The backend sends `Accept: application/vnd.github+json`, `X-GitHub-Api-Version: 2022-11-28`, and `User-Agent: RepoRadar`. Requests are asynchronous and use the configured timeout.

| RepoRadar data | GitHub REST API endpoint |
| --- | --- |
| Owner type and profile | `GET /users/{owner}` |
| User repositories | `GET /users/{owner}/repos` |
| Organization repositories | `GET /orgs/{owner}/repos` |
| Repository details | `GET /repos/{owner}/{repo}` |
| Contributors and commits | `GET /repos/{owner}/{repo}/contributors`, `GET /repos/{owner}/{repo}/commits` |
| Releases | `GET /repos/{owner}/{repo}/releases` |
| Issues and pull requests | `GET /repos/{owner}/{repo}/issues`, `GET /repos/{owner}/{repo}/pulls` |
| GitHub Actions runs | `GET /repos/{owner}/{repo}/actions/runs` |

Repository discovery fetches one page at a time; GitHub allows up to 100 repositories per page, while the UI requests 30. The client follows GitHub's `Link` header for paginated requests and enforces `GITHUB_MAX_PAGES` when fetching all pages.

Public repositories work without authentication. If needed, set `GITHUB_TOKEN` on the backend to raise GitHub's rate limit. Keep it secret: never put it in a `NEXT_PUBLIC_` variable or frontend environment. RepoRadar does not implement OAuth, GitHub App authentication, or private repository access.

The backend distinguishes GitHub rate-limit, authorization, HTTP, and network errors. Rate limits are returned as `429` with applicable retry headers; other upstream failures use sanitized error responses. Individual optional dashboard sections can be marked unavailable if GitHub denies access or a request fails. The application does not currently cache responses, so avoid excessive refreshes and respect GitHub rate limits.

## Screenshots

![RepoRadar dashboard](docs/images/Screenshot-1.png)

## Roadmap

- Add conditional requests/short-lived caching after measuring real API usage and freshness needs.
- Consider GitHub App authentication with narrowly scoped permissions for user-specific or private-repository features.
- Add richer review-state data if it can be obtained without excessive per-pull-request API calls.

## Support

**Support contact:** vst121@gmail.com
