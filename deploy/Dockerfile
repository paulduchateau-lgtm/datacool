# Image serveur Datacool. Multi-architecture (linux/arm64, linux/amd64).
FROM node:24-slim AS frontend
WORKDIR /src
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --ignore-scripts
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim AS base

# Local OCR for scanned pages (French and English models), Apache-2.0.
RUN apt-get update \
 && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-fra tesseract-ocr-eng \
 && rm -rf /var/lib/apt/lists/*

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

COPY --from=ghcr.io/astral-sh/uv:0.10.9 /uv /usr/local/bin/uv

WORKDIR /app
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --extra ner --no-install-project
COPY backend/datacool ./datacool
RUN uv sync --frozen --no-dev --extra ner
# NER model downloaded at build time (pinned revision), never during processing.
ENV DATACOOL_MODELS_DIR=/app/models
RUN /app/.venv/bin/datacool models download gliner_multi-v2.1 && chmod -R a+rX /app/models
COPY --from=frontend /src/dist ./frontend

RUN useradd --uid 10001 --create-home --shell /usr/sbin/nologin datacool \
 && mkdir -p /data && chown datacool /data
USER datacool

ENV DATACOOL_MODE=server \
    DATACOOL_HOST=0.0.0.0 \
    DATACOOL_PORT=8765 \
    DATACOOL_DATA_DIR=/data \
    DATACOOL_KEY_SOURCE=file \
    DATACOOL_MASTER_KEY_FILE=/run/secrets/master_key \
    DATACOOL_FRONTEND_DIR=/app/frontend \
    DATACOOL_OCR_ENGINE=tesseract

EXPOSE 8765
CMD ["/app/.venv/bin/datacool", "serve"]
