import logging
from types import SimpleNamespace

import pytest
from fastapi import FastAPI, Response
from fastapi.testclient import TestClient
from starlette.exceptions import HTTPException

import main
from api.http_errors import BrowserCorsMiddleware, HttpContractMiddleware, http_error
from core.exceptions import ClientError, UnauthorizedError
from depends.services import get_auth


def test_documented_responses() -> None:
    schema = main.app.openapi()
    assert set(schema["paths"]) == {
        "/health",
        "/api/cosmetics",
        "/api/cosmetics/query",
        "/api/cosmetics/presets",
        "/api/cosmetics/presets/{preset_id}",
        "/api/cosmetics/rows",
        "/api/cosmetics/rows/{row}",
        "/api/cosmetics/rows/{row}/cells/{column}",
        "/api/cosmetics/columns",
        "/api/cosmetics/columns/preview",
        "/api/cosmetics/columns/formula-preview",
        "/api/cosmetics/columns/order",
        "/api/cosmetics/columns/{column}",
        "/api/cosmetics/columns/{column}/pin",
        "/api/auth/settings",
        "/api/auth/register",
        "/api/auth/login",
        "/api/auth/me",
        "/api/auth/change-password",
        "/api/auth/refresh",
        "/api/auth/logout",
        "/api/auth/integration-token",
        "/api/workspaces",
        "/api/workspaces/{workspace_id}",
        "/api/workspaces/{workspace_id}/primary",
        "/api/integrations/me",
        "/api/integrations/workspaces",
        "/api/integrations/workspaces/{workspace_id}",
        "/api/integrations/workspaces/{workspace_id}/primary",
        "/api/integrations/cosmetics/schema",
        "/api/integrations/cosmetics/query",
        "/api/integrations/cosmetics/presets",
        "/api/integrations/cosmetics/presets/{preset_id}",
        "/api/integrations/cosmetics/rows",
        "/api/integrations/cosmetics/rows/get",
        "/api/integrations/cosmetics/batch",
        "/api/integrations/cosmetics/batch/destructive",
        "/api/integrations/cosmetics/rows/{row}",
        "/api/integrations/cosmetics/rows/{row}/cells/{column}",
        "/api/integrations/cosmetics/columns",
        "/api/integrations/cosmetics/columns/order",
        "/api/integrations/cosmetics/columns/formula",
        "/api/integrations/cosmetics/columns/{column}",
        "/api/integrations/cosmetics/columns/{column}/pin",
        "/api/integrations/cosmetics/columns/{column}/options",
        "/api/integrations/cosmetics/columns/{column}/formula",
        "/api/integrations/cosmetics/formulas/validate",
        "/api/knowledge/articles",
        "/api/knowledge/articles/{article_id}",
        "/api/knowledge/articles/{article_id}/rename",
        "/api/knowledge/articles/move",
        "/api/knowledge/articles/delete",
        "/api/knowledge/folders",
        "/api/knowledge/folders/{folder_id}/rename",
        "/api/knowledge/folders/move",
        "/api/knowledge/folders/delete",
    }
    assert set(schema["paths"]["/api/auth/me"]) == {"get", "post"}
    assert "HTTPValidationError" not in schema["components"]["schemas"]
    assert set(schema["components"]["schemas"]["ErrorResponse"]["properties"]) == {"detail"}
    for path, methods in schema["paths"].items():
        for method, operation in methods.items():
            responses = operation["responses"]
            empty = path.endswith(("/refresh", "/logout", "/change-password", "/rename", "/delete", "/move"))
            if "/workspaces" in path:
                empty = method == "delete" or path.endswith("/primary")
            if "/cosmetics" in path:
                workspace = next(item for item in operation["parameters"] if item["name"] == "workspace_uuid")
                assert workspace["in"] == "query" and workspace["required"] is False
            empty = empty or (
                path.startswith("/api/cosmetics")
                and method != "get"
                and not path.endswith(("formula-preview", "/query", "/presets"))
            )
            written = path.startswith("/api/integrations/cosmetics") and (
                method == "delete"
                or (
                    method == "post"
                    and not path.endswith(("/options", "/validate", "/query", "/rows/get", "/batch", "/destructive"))
                )
            )
            created = path.endswith(
                ("/cosmetics/rows", "/cosmetics/columns", "/columns/formula", "/cosmetics/presets")
            )
            success = (
                "204"
                if empty
                or (written and not created)
                or (method == "delete" and path.endswith("/integration-token"))
                or (method == "post" and path.endswith("/{article_id}"))
                else "200"
            )
            expected = {success, "400"}
            if path.startswith(
                ("/api/knowledge/", "/api/cosmetics", "/api/integrations", "/api/workspaces")
            ) or path.endswith(("/login", "/me", "/change-password", "/refresh", "/integration-token")):
                expected.add("401")
            if path.endswith(("/cosmetics/query", "/presets/{preset_id}")):
                expected.add("404")
            assert set(responses) == expected, path
            if success == "204":
                assert "content" not in responses[success]
            for code in expected - {success}:
                content = responses[code]["content"]["application/json"]
                assert content["schema"]["$ref"] == "#/components/schemas/ErrorResponse"


def test_routing_and_validation(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(main.app.dependency_overrides, get_auth, object)
    client = TestClient(main.app, follow_redirects=False)
    responses = [
        client.get("/health/"),
        client.post("/health"),
        client.get("/unknown"),
        client.post("/api/auth/login", json={"password": "private"}),
        client.post("/api/auth/login", content='{"private":', headers={"content-type": "application/json"}),
    ]
    for response in responses[-2:]:
        assert response.json() == {"detail": "Проверьте формат и полноту данных запроса"}
    for response in responses:
        assert response.status_code == 400
        assert set(response.json()) == {"detail"}
        assert isinstance(response.json()["detail"], str)
        assert "private" not in response.text


@pytest.mark.parametrize("debug", [False, True])
def test_error_boundary(debug: bool, caplog: pytest.LogCaptureFixture) -> None:
    app = FastAPI(debug=debug, exception_handlers={HTTPException: http_error})
    app.add_middleware(HttpContractMiddleware)

    @app.get("/fail")
    async def fail() -> None:
        raise RuntimeError("private")

    @app.get("/client")
    async def client_failure() -> None:
        raise ClientError("Проверьте данные")

    @app.get("/auth")
    async def auth_failure() -> None:
        raise UnauthorizedError("Неверный пароль")

    @app.get("/http/{code}")
    async def http_failure(code: int) -> None:
        raise HTTPException(code, detail="private")

    @app.get("/raw/{code}")
    async def raw_response(code: int) -> Response:
        return Response("private", status_code=code)

    client = TestClient(app)
    with caplog.at_level(logging.ERROR):
        for path in ("/fail", "/http/500", "/raw/307", "/raw/400"):
            response = client.get(path)
            assert response.status_code == 400
            assert response.json() == {"detail": "Произошла внутренняя ошибка. Попробуйте позже"}
    assert "RuntimeError" in caplog.text
    assert "private" not in caplog.text
    for path in ("/http/401", "/raw/401"):
        response = client.get(path)
        assert response.status_code == 401
        assert response.json() == {"detail": "Пользователь не авторизован"}
    assert client.get("/client").json() == {"detail": "Проверьте данные"}
    assert client.get("/auth").json() == {"detail": "Неверный пароль"}


def test_origin_and_preflight() -> None:
    trusted = "https://dashboard.example.com"
    app = FastAPI()
    app.state.settings = SimpleNamespace(cors_origins=[trusted])
    app.add_middleware(HttpContractMiddleware)
    app.add_middleware(
        BrowserCorsMiddleware,
        allow_origins=[trusted],
        allow_credentials=True,
        allow_methods=["POST"],
        allow_headers=["Content-Type"],
    )
    writes: list[bool] = []

    @app.post("/write")
    def write() -> bool:
        writes.append(True)
        return True

    client = TestClient(app)
    preflight = {"Origin": trusted, "Access-Control-Request-Method": "POST"}
    response = client.options("/write", headers=preflight)
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == trusted
    assert response.headers["access-control-allow-credentials"] == "true"
    with_type = client.options("/write", headers=preflight | {"Access-Control-Request-Headers": "content-type"})
    assert with_type.status_code == 200
    assert "content-type" in with_type.headers["access-control-allow-headers"].lower()
    rejected = {"Origin": "https://other.example.com"}
    denied = client.options("/write", headers=preflight | rejected)
    assert denied.status_code == 400
    assert set(denied.json()) == {"detail"}
    for headers in (rejected, {"Origin": "null"}, {"Sec-Fetch-Site": "cross-site"}):
        response = client.post("/write", headers=headers)
        assert response.status_code == 400
        assert set(response.json()) == {"detail"}
        assert "access-control-allow-origin" not in response.headers
    assert not writes
    assert client.post("/write", headers={"Origin": "http://testserver"}).status_code == 200
    assert client.post("/write").status_code == 200
    assert client.post("/write", headers={"Origin": trusted}).headers["access-control-allow-origin"] == trusted
    assert len(writes) == 3


def test_dictionary_schema() -> None:
    schemas = main.app.openapi()["components"]["schemas"]
    for name in ("ColumnSettings", "TableColumn"):
        options = schemas[name]["properties"]["options"]
        multiple = schemas[name]["properties"]["multiple"]
        assert options["description"] and multiple["description"]
        assert options["anyOf"][0]["type"] == "array"
    for name in ("DictionaryOptionInput", "DictionaryOptionOutput"):
        option = schemas[name]
        assert all(option["properties"][field]["description"] for field in ("uuid", "label"))
        assert ("uuid" in option["required"]) is (name == "DictionaryOptionOutput")
    assert "dictionary" in schemas["ColumnType"]["enum"]
    assert any(schema.get("type") == "array" for schema in schemas["CellValue"]["anyOf"])
