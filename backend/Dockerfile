FROM ghcr.io/astral-sh/uv:0.12.10 AS uv
FROM python:3.12-slim

RUN groupadd --system app && useradd --system --gid app --create-home app
COPY --from=uv /uv /uvx /bin/

WORKDIR /app
RUN chown app:app /app
COPY --chown=app:app pyproject.toml uv.lock ./
USER app
RUN uv sync --frozen --no-dev --no-install-project --compile-bytecode

COPY --chown=app:app app ./app

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
