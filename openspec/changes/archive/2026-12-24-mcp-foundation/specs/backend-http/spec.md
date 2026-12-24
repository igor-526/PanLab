## ADDED Requirements

### Requirement: Единая форма ошибок интеграционного API
Маршруты `/api/integrations` и `/api/auth/integration-token` SHALL следовать общим правилам кодов 200, 204, 400, 401 и единственного строкового поля `detail`, а OpenAPI MUST содержать новые операции.

#### Scenario: OpenAPI
- **WHEN** клиент получает `/openapi.json`
- **THEN** три операции токена и `GET /api/integrations/me` описаны, кроме 200/204 присутствуют только 400 и 401

