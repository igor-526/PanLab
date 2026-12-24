#!/bin/sh
set -eu
# Журнал доступа ведёт собственный middleware с маскированием токена в пути.
exec uv run --no-sync uvicorn main:app --app-dir src --host 0.0.0.0 --port 8000 --no-access-log
