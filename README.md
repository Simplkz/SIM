# SIMA

**SIMA** — новый проект системы контроля импортных и локальных поставок, каталога, остатков и управляемого пополнения для рынка Казахстана. Это отдельный продуктовый кодовый базис; CostPilot остаётся legacy-источником, а не частью runtime этого репозитория.

## Текущий этап

Репозиторий содержит SIMA blueprint, проектные документы и FastAPI-каркас. API имеет `GET /health/live` и `GET /health/ready` с ограниченной TCP-проверкой PostgreSQL. CP-005 добавил начальную Alembic-схему identity и синтетические PostgreSQL-контракты; readiness по-прежнему не подтверждает credentials, схему или статус миграций. В CP-006/007 реализована provider-neutral проверка OIDC ID-токена, короткий серверный сеанс, tenant context и tenant-scoped RLS для identity-таблиц. Текущая ветка CP-008 добавляет журнал аудита и транзакционный outbox; GitHub Actions run 42061809783 прошёл 44/44 синтетических теста. Реальный OIDC-провайдер, PKCE flow, MFA, приглашения, восстановление, постоянный worker и доменные API пока не подключены. Проект не готов к пилоту или production.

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

CP-005 имеет строгий GitHub CI PASS на head `5000fc9208c35fc3753d1932e7bc47bf5e369a8a`: lock/export, миграционный цикл, Compose-smoke и 20/20 тестов. В CP-006/007 приложение получает только SELECT через RLS и вызывает ограниченные security-definer процедуры для challenge/session. GitHub Actions run 42057395294 на code commit `9f43a37a88ea1e7daebab5ca5327151a4ee0be9c` подтвердил lock/export, миграционный цикл и 36/36 тестов; использовались только синтетические данные. Для psycopg остаются открытыми лицензионная и supply-chain проверки CP-002.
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

Завершить CP-008: подключить worker dispatcher и обработчики к будущим доменным командам, сохранив функцию-only доступ и inbox idempotency. Затем повторно пройти G1 после CP-006–008 и контрольных решений. Полный G0 остаётся NOT PASSED: правовые, финансовые и инфраструктурные риски не закрыты, поэтому реальные данные и пилот заблокированы.


## CP-006/007/008 — текущий GitHub этап

Отдельная feature-ветка `codex/sima-cp008-audit-outbox-20261105`, основанная на проверенной CP-006/007, добавляет OIDC ID-token verification (RS256/JWKS, issuer/audience/nonce), одноразовые state/nonce challenge, хешированные opaque cookies, серверный logout и tenant context в одной транзакции. RLS действует на identity-таблицах tenant/legal entity; application DB role не пишет membership и не читает таблицы сессий. GitHub Actions run [42057395294](https://github.com/Simplkz/SIMA/actions/runs/42057395294) подтвердил миграции и **36/36 синтетических тестов** на code commit `9f43a37a88ea1e7daebab5ca5327151a4ee0be9c`; тесты используют синтетические RSA-ключи и PostgreSQL fixtures A/B.

Это ограниченная основа, а не законченный вход: провайдер не выбран, authorize/callback/PKCE, MFA, приглашения, восстановление и onboarding не сделаны. Нет доменных таблиц, файлов, экспортов или worker, поэтому они не покрыты RLS текущего этапа. CP-008 добавляет append-only audit и outbox state machine. Его envelope хранит только request/actor/tenant/entity/event/subject identifiers, без произвольного payload. Worker role имеет доступ только через ограниченные функции; реальные domain handlers и постоянно работающий dispatcher ещё не включены. GitHub Actions [run 42061809783](https://github.com/Simplkz/SIMA/actions/runs/42061809783) подтвердил code commit `81ee438f857c093cd3d8252dd4f929d928363389`: lock/export, миграционный цикл и 44/44 синтетических теста. Полный CP-008 ещё требует постоянно работающего dispatcher и доменных handlers; детали в [статусе реализации](docs/implementation-status.md).