# Dev-only, concise Dockerfile using UV per Astral docs
# Base Python image
FROM python:3.11-slim

WORKDIR /app

# System deps for PDF/image processing
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    poppler-utils \
    && rm -rf /var/lib/apt/lists/*

# Install uv (fast Python package manager)
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Copy metadata and install deps
COPY pyproject.toml ./
# Install deps directly from pyproject (no packaging of the app)
RUN uv pip install --system --no-cache -r pyproject.toml

# Copy app source
COPY ./app ./app

# Prepare dirs
RUN mkdir -p /app/uploads /app/data /app/chroma_db

ENV PYTHONPATH=/app \
    PYTHONUNBUFFERED=1

EXPOSE 8000

# Hot-reload for local dev
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
