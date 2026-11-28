# Image serveur Cloak. Multi-architecture (linux/arm64, linux/amd64).
FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

COPY --from=ghcr.io/astral-sh/uv:0.10.9 /uv /usr/local/bin/uv

WORKDIR /app
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY backend/cloak ./cloak
RUN uv sync --frozen --no-dev

RUN useradd --uid 10001 --create-home --shell /usr/sbin/nologin cloak \
 && mkdir -p /data && chown cloak /data
USER cloak

ENV CLOAK_MODE=server \
    CLOAK_HOST=0.0.0.0 \
    CLOAK_PORT=8765 \
    CLOAK_DATA_DIR=/data \
    CLOAK_KEY_SOURCE=file \
    CLOAK_MASTER_KEY_FILE=/run/secrets/master_key

EXPOSE 8765
CMD ["/app/.venv/bin/cloak", "serve"]
