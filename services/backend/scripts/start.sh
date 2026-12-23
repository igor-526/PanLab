#!/bin/sh
set -eu
if [ -n "${POSTGRES_PASSWORD:-}" ] && [ "${SKIP_MIGRATIONS:-false}" != true ]; then
    uv run --no-sync alembic upgrade head
fi
exec uv run --no-sync uvicorn main:app --app-dir src --host 0.0.0.0 --port 8000
