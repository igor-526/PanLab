import os

# Приложение настраивает SDK уже при импорте модулей тестов.
for name in list(os.environ):
    if name.startswith("SENTRY_") or name in {"APP_TITLE", "ENVIRONMENT"}:
        del os.environ[name]

for name in (
    "CORS_ORIGINS",
    "REGISTRATION_ENABLED",
    "DEBUG",
    "JWT_ALGORITHM",
    "ACCESS_TOKEN_EXPIRE_MINUTES",
    "REFRESH_TOKEN_EXPIRE_DAYS",
):
    os.environ.pop(name, None)
os.environ["JWT_SECRET_KEY"] = "unit-test-only-" * 4
