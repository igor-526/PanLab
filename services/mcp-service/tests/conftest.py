import os

for name in list(os.environ):
    if name.startswith("SENTRY_") or name in {"ENVIRONMENT", "DEBUG", "BACKEND_URL"}:
        del os.environ[name]
os.environ["BACKEND_URL"] = "http://backend.test"
