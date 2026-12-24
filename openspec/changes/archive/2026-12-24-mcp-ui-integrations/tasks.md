## 1. Frontend

- [x] 1.1 Типы `types/api/integrations.ts`, `config/mcp.ts` (+ тест), `VITE_MCP_BASE_URL` в Dockerfile и compose, метод DELETE уже поддержан клиентом
- [x] 1.2 `features/integrations`: сервис, хук, ui (токен, диалоги, копирование, инструкции), страница, публичный индекс
- [x] 1.3 Маршрут `/integrations`, ссылка «Интеграции» в профиле
- [x] 1.4 Unit-тесты (Vitest, MSW) и e2e Playwright
- [x] 1.5 `make format`, `make lint`, `make test`

## 2. Документация и проверка

- [x] 2.1 `frontend.md`, `mcp.md`, `smoke.md`, README, CHANGELOG, сверка инструкций клиентов с официальной документацией
- [x] 2.2 `make be`, `make fe`, `make mcp`, /health, e2e, проверка перевыпуска и отзыва через `mcp_call.py`

