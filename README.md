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

Runtime: Python 3.14.10 and uv 0.13.7. API dependencies are exact-version pinned; uv.lock records transitive versions and hashes, while requirements.txt is its hash-pinned export. CP-004 GitHub Actions run 42038002409 passed lock/export validation, 14/14 unit/ASGI tests, and the ephemeral loopback Compose smoke. CI action commits and the ubuntu-24.04 runner label are pinned. Local Windows Compose was not run.

CP-005 adds Alembic migrations and synthetic PostgreSQL relationship contracts. The current CP-005 PR must pass a strict committed-lock run before this stage is accepted. The app DB role has no table access yet; authentication and row-level isolation remain CP-006/007. The psycopg adapter is LGPL-3.0-only and the pinned PyPI release has no provenance; license and supply-chain review remain open under CP-002.
## Локальная среда

В Windows PowerShell из корня репозитория:

```powershell
Copy-Item .env.example .env
docker compose config --quiet
docker compose up --build --detach
docker compose --profile migration run --rm migrate upgrade head
Invoke-WebRequest http://127.0.0.1:8000/health/ready
docker compose down
```

Порты API и PostgreSQL привязаны к loopback. Локальные данные сохраняются в named volume; обычный `docker compose down` его не удаляет. `docker compose down --volumes` удаляет локальную БД. Синтетический пароль из `.env.example` предназначен только для локального стенда.

## Границы и безопасность

До прохождения G0 не переносим пользовательские данные, legacy-схему или финансовые формулы и не подключаем production-инфраструктуру. Любая будущая tenant/legal entity модель должна проверять права на сервере и в БД. Не добавлять секреты, клиентские документы и реальные персональные данные в GitHub.

Staging, production и платежи не настроены этим переносом. AI остаётся необязательным поздним этапом и не должен быть источником расчётных или правовых решений.

## Следующий шаг

Завершить CP-005 миграциями tenants/users/legal_entities/memberships, минимальными DB roles и синтетическими FK/role-grant contract tests. Затем CP-006 auth/OIDC, CP-007 permissions/RLS, CP-008 persistent audit/outbox и G1 review. Юридические, финансовые и инфраструктурные риски остаются; реальные данные и пилот заблокированы.
