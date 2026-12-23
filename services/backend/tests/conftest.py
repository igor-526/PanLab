import os

# Приложение настраивает SDK уже при импорте модулей тестов.
for name in list(os.environ):
    if name.startswith("SENTRY_") or name in {"APP_TITLE", "ENVIRONMENT"}:
        del os.environ[name]
