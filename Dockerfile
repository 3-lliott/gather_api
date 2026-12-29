
FROM python:3.12-slim

WORKDIR /app

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Configure Python and uv
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV UV_COMPILE_BYTECODE=1
ENV UV_LINK_MODE=copy

# Copy project files
COPY . .

# Install production dependencies
RUN uv sync --frozen --no-dev

# Start the API
CMD ["sh", "-c", "uv run --no-sync alembic upgrade head && uv run --no-sync uvicorn gather_api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
