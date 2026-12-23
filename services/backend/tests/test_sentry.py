from unittest.mock import patch

import pytest
from pydantic import ValidationError
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration

from settings import SentrySettings
from utils.configure_sentry import configure_sentry


def test_disabled_by_default() -> None:
    with patch("sentry_sdk.init") as init:
        configure_sentry(SentrySettings(), "test")
        init.assert_not_called()


def test_missing_dsn(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SENTRY_ENABLED", "true")
    with patch("sentry_sdk.init") as init:
        with pytest.raises(ValueError, match="SENTRY_DSN"):
            configure_sentry(SentrySettings(), "test")
        init.assert_not_called()


@pytest.mark.parametrize("environment", ["", "staging"])
def test_sentry_options(monkeypatch: pytest.MonkeyPatch, environment: str) -> None:
    dsn = "https://public@example.invalid/1"
    monkeypatch.setenv("SENTRY_ENABLED", "true")
    monkeypatch.setenv("SENTRY_DSN", dsn)
    monkeypatch.setenv("SENTRY_TRACES_SAMPLE_RATE", "0.25")
    monkeypatch.setenv("SENTRY_RELEASE", "test-release")
    monkeypatch.setenv("SENTRY_ENVIRONMENT", environment)
    with patch("sentry_sdk.init") as init:
        configure_sentry(SentrySettings(), "test")
        init.assert_called_once()
        options = init.call_args.kwargs
        assert options["dsn"] == dsn
        assert options["environment"] == (environment or "test")
        assert options["traces_sample_rate"] == 0.25
        assert options["release"] == "test-release"
        assert options["max_request_body_size"] == "never"
        assert {type(value) for value in options["integrations"]} == {FastApiIntegration, SqlalchemyIntegration}


@pytest.mark.parametrize("value", ["-0.1", "1.1"])
def test_invalid_sampling_rate(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv("SENTRY_TRACES_SAMPLE_RATE", value)
    with pytest.raises(ValidationError):
        SentrySettings()
