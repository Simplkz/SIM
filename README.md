# SIMA

**SIMA** — новый проект системы контроля импортных и локальных поставок, каталога, остатков и управляемого пополнения для рынка Казахстана. Это отдельный продуктовый кодовый базис; CostPilot остаётся legacy-источником, а не частью runtime этого репозитория.

## Текущий этап

Репозиторий содержит SIMA blueprint, проектные документы и FastAPI-каркас. API имеет `GET /health/live` и намеренно неготовый `GET /health/ready` (503 до подключения реального DB probe), валидируемую конфигурацию и защитные HTTP-заголовки. БД, Auth/OIDC, tenant-контекст, аудит и бизнес-операции ещё не реализованы. Проект не готов к пилоту или production.

## Структура

- `apps/api/` — FastAPI-каркас, lock, конфигурация, readiness/liveness и ASGI tests.
- `docs/blueprint/` — исходный план и архитектурные материалы SIMA.
- `docs/product-scope.md` — черновик паспорта R1.
- `docs/compliance/data-map.md` — начальная карта данных CP-002; требует повторной проверки для SIMA.
- `docs/adr/` — варианты стека и эксплуатации; решение не принято.
- `docs/domain/catalog-supplier-contracts.md` — проект контракта каталога/поставщиков и tenant/legal entity isolation; это ещё не схема или API.
- `docs/migration/costpilot-reuse-map.md` — что можно изучить для выборочного переноса из legacy.
- `docs/implementation-status.md` и `tasks/README.md` — статус и CP-этапы.
- `docs/decisions/OWNER-CP-G0-CHECKLIST.md` — вопросы и материалы владельцу для CP-001–003, G0 и CP-005.
- `docs/decisions/G0-CP005-OWNER-RECORD-2026-11-05.md` — ограниченное разрешение разработки на синтетических данных и принятые технические defaults CP-005.

## Python runtime и проверки

Runtime закреплён: Python `3.14.10`, FastAPI `0.161.1`, Uvicorn `0.54.0`, uv `0.13.7`. `apps/api/uv.lock` фиксирует транзитивные зависимости; hash-pinned `requirements.txt` — совместимый экспорт, сверяемый CI.

GitHub Actions `.github/workflows/sima-api.yml` проверяет `uv lock --check`, locked installation, совпадение export и 2 ASGI теста. Первый прогон — [run 42006671690: PASS](https://github.com/Simplkz/SIMA/actions/runs/42006671690); повторный прогон на обновлённом snapshot — [run 42006932642: PASS](https://github.com/Simplkz/SIMA/actions/runs/42006932642). Оба выполнили lock check/export comparison и прошли **2/2 теста**. Текущие подробности приведены в `docs/implementation-status.md`.

## Границы и безопасность

До прохождения G0 не переносим пользовательские данные, legacy-схему или финансовые формулы и не подключаем production-инфраструктуру. Любая будущая tenant/legal entity модель должна проверять права на сервере и в БД. Не добавлять секреты, клиентские документы и реальные персональные данные в GitHub.

Staging, production и платежи не настроены этим переносом. AI остаётся необязательным поздним этапом и не должен быть источником расчётных или правовых решений.

## Следующий шаг

По прямому поручению владельца записан limited GO только для разработки на синтетических данных и приняты технические defaults CP-005: [запись решения](docs/decisions/G0-CP005-OWNER-RECORD-2026-11-05.md). Полный G0 остаётся NOT PASSED: CP-002 проверки, метрики/экспертная валидация CP-001 и факты инфраструктуры CP-003 не закрыты. Следовать порядку blueprint: CP-004 среда/CI → CP-005 базовая схема → CP-006–009 основы безопасности → G1 → CP-010/011 каталог. Реальные данные и hosted-пилот заблокированы до доказательств.
