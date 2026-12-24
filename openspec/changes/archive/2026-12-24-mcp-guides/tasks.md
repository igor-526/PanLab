## 1. mcp-service

- [x] 1.1 Реестр тем (`GuideTopic`, `GUIDES`), `GuideProtocol`, `utils/guides.py`, `GuideService`, настройка `GUIDES_DIR`, удаление `FormulaGuide*`; тесты сервиса
- [x] 1.2 `api/guides.py`: `get_guide`, ресурсы `panlab://guides` и `panlab://guides/{topic}`, основная инструкция в `main.py`; алиас `get_formula_guide` и ресурс `panlab://formulas/guide`
- [x] 1.3 Правило про UUID в `get_table_schema` и промптах, ссылка на `get_guide("formulas")`; обновить тесты `tools/list`, `prompts`, `resources/list`, добавить тест новой темы
- [x] 1.4 `Dockerfile` (`COPY --from=docs . /app/docs`, `GUIDES_DIR`)
- [x] 1.5 `make format`, `make lint`, `make test` (≥90%), `basedpyright`

## 2. Документация и проверка

- [x] 2.1 `docs/instructions/mcp.md` (раздел «Руководства», добавление темы), `mcp-smoke`, `docs/CHANGELOG.md`
- [x] 2.2 `make mcp`, `/health`, точечный smoke руководств, запись в brief
