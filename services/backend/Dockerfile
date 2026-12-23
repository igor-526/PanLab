FROM python:3.15.3-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src

WORKDIR /app

RUN pip install --no-cache-dir uv==0.14.0

COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --locked --no-dev

COPY src ./src

EXPOSE 8000
COPY alembic.ini scripts/start.sh ./
COPY migrations ./migrations
CMD ["sh", "start.sh"]
