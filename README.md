# SIMA

**SIMA** — новый проект системы контроля импортных и локальных поставок, каталога, остатков и управляемого пополнения для рынка Казахстана. Это отдельный продуктовый кодовый базис; CostPilot остаётся legacy-источником, а не частью runtime этого репозитория.

## Текущий этап

Репозиторий содержит SIMA blueprint, проектные документы и FastAPI-каркас. API имеет `GET /health/live` и `GET /health/ready` с ограниченной TCP-проверкой PostgreSQL, валидируемую конфигурацию и защитные HTTP-заголовки. TCP-check не подтверждает credentials, схему или миграции. БД, Auth/OIDC, tenant-контекст, аудит и бизнес-операции ещё не реализованы. Проект не готов к пилоту или production.

Решение владельца разрешает только разработку и проверки с синтетическими данными в отдельной GitHub feature-ветке. Полный G0 не пройден; ограничения и открытые риски перечислены в [статусе реализации](docs/implementation-status.md).

## Структура

- `apps/api/` — FastAPI-каркас, hash-pinned lock, конфигурация, Dockerfile, readiness/liveness и ASGI/unit tests.
- `compose.yaml` — loopback-only локальный PostgreSQL и API; `docker compose down` сохраняет именованный том.
- `docs/blueprint/` — исходный план и архитектурные материалы SIMA.
- `docs/product-scope.md` — черновик паспорта R1.
- `docs/compliance/data-map.md` — начальная карта данных CP-002; требует повторной проверки для SIMA.
- `docs/adr/` — варианты стека и эксплуатации; инфраструктурный провайдер пока не выбран.
- `docs/domain/catalog-supplier-contracts.md` — CP-005 технические defaults каталога/поставщиков и tenant/legal entity isolation; схема и API ещё не реализованы.
- `docs/migration/costpilot-reuse-map.md` — что можно изучить для выборочного переноса из legacy.
- `docs/implementation-status.md` и `tasks/README.md` — статус и CP-этапы.
- `docs/decisions/OWNER-CP-G0-CHECKLIST.md` — вопросы и материалы владельцу для CP-001–003, G0 и CP-005.
- `docs/decisions/G0-CP005-OWNER-RECORD-2026-11-05.md` — limited GO на синтетическую разработку, принятые CP-005 technical defaults и открытые риски.

## Python runtime и проверки

Runtime закреплён: Python `3.14.10`, FastAPI `0.161.1`, Uvicorn `0.54.0`, uv `0.13.7`. `apps/api/uv.lock` фиксирует транзитивные зависимости; hash-pinned `requirements.txt` сверяется CI.

Исторические GitHub Actions [run 42006671690](https://github.com/Simplkz/SIMA/actions/runs/42006671690) и [run 42006932642](https://github.com/Simplkz/SIMA/actions/runs/42006932642) прошли lock/export проверки и **2/2 ранних ASGI теста**. Они не покрывают текущие изменения конфигурации, TCP readiness и Compose smoke test. Для текущего push branch combined status не предоставил проверок; CI нужно подтвердить PR-run до объявления CP-004 завершённым. Локальные тесты не запускались. Точные результаты приведены в `docs/implementation-status.md`.

## Локальная среда

В Windows PowerShell из корня репозитория:

```powershell
Copy-Item .env.example .env
docker compose config --quiet
docker compose up --build --detach
Invoke-WebRequest http://127.0.0.1:8000/health/ready
docker compose down
```

Порты API и PostgreSQL привязаны к loopback. Локальные данные сохраняются в named volume; обычный `docker compose down` его не удаляет. `docker compose down --volumes` удаляет локальную БД. Синтетический пароль из `.env.example` предназначен только для локального стенда.

## Границы и безопасность

До прохождения G0 не переносим пользовательские данные, legacy-схему или финансовые формулы и не подключаем production-инфраструктуру. Любая будущая tenant/legal entity модель должна проверять права на сервере и в БД. Не добавлять секреты, клиентские документы и реальные персональные данные в GitHub.

Staging, production и платежи не настроены этим переносом. AI остаётся необязательным поздним этапом и не должен быть источником расчётных или правовых решений.

## Следующий шаг

Следовать плану blueprint: завершить CP-004 (воспроизводимое окружение и успешный актуальный CI) → CP-005 базовые schema/migrations и синтетические A/B contract tests → CP-006 auth/OIDC → CP-007 tenant isolation/RLS → CP-008 persistent audit/outbox → G1 review → CP-010/011 каталог. Полный G0, клиентские данные и hosted pilot остаются заблокированы до сбора проверяющих и инфраструктурных доказательств.
