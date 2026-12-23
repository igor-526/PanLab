from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

import main
from utils import database


def test_empty_startup(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(database, "DatabaseSettings", lambda: pytest.fail("Неожиданное подключение к БД"))
    run = AsyncMock(wraps=main.seeds.run_seeding)
    monkeypatch.setattr(main.seeds, "run_seeding", run)
    with TestClient(main.app) as client:
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}
        spec = client.get("/openapi.json").json()
        assert spec["info"]["title"] == "PanLab"
        assert list(spec["paths"]) == ["/health"]
        assert list(spec["paths"]["/health"]) == ["get"]
        assert client.get("/auth/status").status_code == 404
    run.assert_awaited_once_with(main.seeds.SOURCES)


def test_startup_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(main.seeds, "run_seeding", AsyncMock(side_effect=ValueError("Ошибка источника")))
    close = AsyncMock()
    monkeypatch.setattr(main, "close_database", close)
    with pytest.raises(ValueError, match="Ошибка источника"), TestClient(main.app):
        pytest.fail("Приложение запустилось после ошибки")
    close.assert_awaited_once()
