# RepoRadar

RepoRadar is a lightweight dashboard for exploring public GitHub repositories and reviewing their recent development activity. It reads live data from the official GitHub REST API; production features do not use fabricated repository data.

## Features

- Discover public repositories for a GitHub user or organization.
- Sort by update time or name, filter by language and archived status, and page through results.
- Review repository details, stars, forks, open issues, contributors, recent commits, releases, pull requests, and GitHub Actions runs.
- View issue labels and assignees, pull request author and requested reviewers, and workflow status/conclusion.
- Use clear loading, empty, error, and unavailable-data states. Some GitHub endpoints (notably Actions) may restrict unauthenticated access; unavailable sections are identified instead of represented as known data.
- Responsive interface; no account, database, or GitHub token is required for public repositories.

## Architecture

```text
Browser (Next.js) --> FastAPI API --> Official GitHub REST API
```

- `backend/app/api/` defines HTTP routes and dependencies.
- `backend/app/services/` composes GitHub responses into discovery and dashboard results.
- `backend/app/github/` owns asynchronous HTTP requests, bounded pagination, and GitHub error classification.
- `backend/app/models.py` validates GitHub and API response data with Pydantic.
- `frontend/src/app/` contains the Next.js App Router shell; `components/`, `lib/`, and `types/` contain UI, backend communication, and domain types.
- The application is stateless and has no database. GitHub calls are made only by the backend, where optional server-side token configuration can be added without exposing credentials to the browser.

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

## GitHub API integration

RepoRadar uses the official GitHub REST API with `Accept: application/vnd.github+json`, a declared API version, an application User-Agent, and asynchronous httpx requests. List endpoints support page sizes up to GitHub's 100-item limit; interactive discovery exposes page navigation. The client follows same-origin `Link` pagination, enforces a configurable cap for all-pages requests, and reports a cap instead of silently returning partial results.

The backend classifies rate-limit, authorization, HTTP, and network failures; forwards useful rate-limit retry/reset headers; and does not include credentials in its public error responses. Optional dashboard sections can be marked unavailable when GitHub permissions or plan settings prevent access. Only public repository data is supported initially. No OAuth or GitHub App permissions are requested.

Unauthenticated GitHub requests have a lower rate limit than authenticated requests. An optional backend-only token may raise that limit. The current implementation does not cache responses; avoid aggressive polling and heed rate-limit responses.

## Screenshots

![RepoRadar dashboard](docs/images/Screenshot-1.png)

## Roadmap

- Add conditional requests/short-lived caching after measuring real API usage and freshness needs.
- Consider GitHub App authentication with narrowly scoped permissions for user-specific or private-repository features.
- Add richer review-state data if it can be obtained without excessive per-pull-request API calls.
- Add deployment-specific configuration for the public demo.

## Deploy to Vercel

Deploy the backend and frontend as separate Vercel projects from this repository:

1. Import the repository as a Vercel project with **Root Directory** set to `backend`. The FastAPI entrypoint is declared as `app.main:app` in `backend/pyproject.toml`; Vercel installs the dependencies from that file.
2. Set backend production environment variables as needed, then deploy and verify `https://<backend-domain>/health` and `https://<backend-domain>/docs`. The default CORS setting allows only localhost until you configure the production frontend origin in step 4.
3. Import the same repository as a second Vercel project with **Root Directory** set to `frontend` and the Next.js framework preset. Set `NEXT_PUBLIC_API_BASE_URL` to the backend's public origin (for example, `https://<backend-domain>`), then deploy the frontend.
4. Add the deployed frontend's exact origin to the backend's production `CORS_ORIGINS` value (for example, `["https://<frontend-domain>"]`) and redeploy the backend. Do not include a path or trailing slash in an origin.
5. Open the frontend, search for a public GitHub owner such as `vercel`, and open a repository. This exercises the frontend, API, and GitHub integration together.

Vercel environment variable changes apply to new deployments. Redeploy after changing `CORS_ORIGINS` or `NEXT_PUBLIC_API_BASE_URL`. Keep any `GITHUB_TOKEN` backend-only; the application works without one for public repositories.

## Support

**Support contact:** vst121@gmail.com
