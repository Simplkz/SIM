# SIMA

**SIMA** — новый проект системы контроля импортных и локальных поставок, каталога, остатков и управляемого пополнения для рынка Казахстана. Это отдельный продуктовый кодовый базис; CostPilot остаётся legacy-источником, а не частью runtime этого репозитория.

## Текущий этап

Репозиторий содержит SIMA blueprint, проектные документы и FastAPI-каркас. API имеет `GET /health/live` и `GET /health/ready` с ограниченной TCP-проверкой PostgreSQL. CP-005 добавил начальную Alembic-схему identity и синтетические PostgreSQL-контракты; readiness не подтверждает credentials, схему или статус миграций. CP-006/007 реализуют provider-neutral проверку OIDC ID-токена, короткий серверный сеанс, tenant context и tenant-scoped RLS для identity-таблиц. CP-008 теперь включает append-only аудит, transactional outbox и one-shot dispatcher/handler contract. GitHub Actions [run 42066982373](https://github.com/Simplkz/SIMA/actions/runs/42066982373) прошёл **47/47 синтетических тестов**, включая повторную доставку и изоляцию синтетической операции. Постоянный worker-процесс, реальные доменные handlers и API, OIDC provider/PKCE, MFA и приглашения не подключены. Проект не готов к пилоту или production.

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

CP-008 dispatcher/handler contract and synthetic domain-event flow реализованы и прошли технический G1 recheck на synthetic-only scope. CP-009 начат отдельным web-каркасом в `apps/web`; он не подключён к реальной авторизации, API или данным. Затем требуется независимая проверка остаточных security/control вопросов. Полный G0 остаётся NOT PASSED: правовые, финансовые и инфраструктурные риски не закрыты, поэтому реальные данные и пилот заблокированы.


## CP-006/007/008 — текущий GitHub этап

Отдельная feature-ветка `codex/sima-cp008-audit-outbox-20261105` основана на проверенной CP-006/007. В ней есть OIDC ID-token verification, одноразовые state/nonce challenges, хешированные opaque cookies, server-side logout и tenant context в одной транзакции. RLS действует на identity-таблицах tenant/legal entity; application DB role не пишет membership и не читает таблицы сессий.

CP-008 добавляет append-only audit и transactional outbox с envelope только из идентификаторов. Worker role не имеет прямого table access и выполняет claim/progress/inbox/retry/complete через ограниченные функции. Новый `sima.worker.OutboxDispatcher` задаёт one-shot contract: lease фиксируется до обработки, а domain effect + inbox + completion фиксируются атомарно; безопасный код ошибки записывается отдельно. В synthetic интеграционных тестах обработчик меняет только tenant-scoped fixture: проверены commit/rollback, retry после сбоя, inbox replay без повторного эффекта, отказ неизвестной версии события и ссылка на чужой tenant.

GitHub Actions [run 42066982373](https://github.com/Simplkz/SIMA/actions/runs/42066982373) на commit `9c3ad75916e6f57b14c5fc6874c4fd137e1ab165` прошёл lock/export, loopback-only Compose, ephemeral PostgreSQL, Alembic upgrade/downgrade/re-upgrade, readiness и **47/47 тестов**. Это повторный технический G1 recheck для реализованного synthetic CP-006–008 scope; запись и ограничения находятся в [G1 recheck](docs/decisions/G1-TECHNICAL-RECHECK-2026-11-05.md).

Полный sign-off остаётся открытым. Нет постоянного worker-процесса, настоящих доменных таблиц/команд/API и административной процедуры dead-letter retry; не проходили независимый security review и внешнее WORM-хранилище. OIDC provider, PKCE, MFA, приглашения и восстановление также не реализованы. CP-009 web-каркас реализован в PR #5; приложение не подключает OIDC, API или доменные записи. Full G0 остаётся NOT PASSED, поэтому реальные данные, пилот, staging и production запрещены.\n
## CP-009 — первый веб-каркас (2026-11-05)

Работа ведётся только в ветке `codex/sima-cp009-web-shell-20261105`; draft [PR #5](https://github.com/Simplkz/SIMA/pull/5) основан на CP-008 ветке `codex/sima-cp008-audit-outbox-20261105`. Интерфейс в `apps/web` использует Next.js/TypeScript, тёмную navy-навигацию и фиолетовый акцент, адаптируется для телефона, содержит базовый RU/KZ-словарь, обзор, пустое состояние каталога, уведомление о не подключённом сервисе и доступное мобильное меню.

Кнопка SSO намеренно отключена. Ссылка на демонстрацию открывает только интерфейсный режим с двумя синтетическими вариантами организации; это не создаёт сессию, не подтверждает членство и не обращается к API. Переключение очищает только состояние формы поиска в текущей странице. На мобильном закрытая боковая панель исключена из клавиатурного обхода. Для каталога не выдуманы строки, поля, кнопки CRUD или метрики; доменная схема каталога и её формы не входят в CP-009.

GitHub Actions [run 42072296247](https://github.com/Simplkz/SIMA/actions/runs/42072296247) на проверенном web commit `68ad70df879746ab44c075758df01d7ee7afabb5` прошёл: pinned Node/npm, `npm ci`, TypeScript, Chromium Playwright (**4/4 браузерных теста, 16.5 s**) и production build Next.js 15.5.28 (маршруты `/` и `/workspace` статически собраны). Первый запуск [42071577770](https://github.com/Simplkz/SIMA/actions/runs/42071577770) обнаружил неоднозначные test selectors; исправления вошли в проверенный commit. Базовый CP-008 API run [42067443096](https://github.com/Simplkz/SIMA/actions/runs/42067443096) ранее прошёл **47/47 тестов**. На этом CP-009 не изменял API.

Работа выполнена через GitHub API без локального checkout. GitHub Actions запускает приложение только внутри эфемерного runner; публичный web Preview не создавался. Для проверяемой пользователем ссылки потребуется отдельный согласованный шаг размещения. Не менялись `main`, staging, production, legacy CostPilot, реальные данные, платежи или OIDC provider. Full G0 остаётся NOT PASSED; реальные данные и пилот заблокированы.

Остаётся: выбрать/настроить OIDC provider и реализовать настоящий browser flow; подключить web к API через серверную проверку CP-006/007; согласовать доменный контракт каталога до таблиц/форм/CRUD; провести независимый security review и закрыть юридические, финансовые, privacy, hosting и recovery вопросы. Ни один UI-переключатель не заменяет серверную tenant authorization.
## CP-010 — каталог товаров (реализован, synthetic-only)

- Владелец подтвердил все CP-010 рекомендации 2026-11-05. Реализация идёт в отдельной ветке `codex/sima-cp010-catalog-contract-20261105`, draft [PR #6](https://github.com/Simplkz/SIMA/pull/6) поверх CP-009; merge не выполнялся.
- Alembic migration `0005_catalog` добавляет tenant-категории и товары, справочник контролируемых единиц, GTIN-8/12/13/14 с контрольной цифрой, точные десятичные количества упаковок, типизированные атрибуты, tenant-scoped уникальность, неизменяемые ревизии продукта, архивирование, составные FK и RLS.
- FastAPI read API: `GET /v1/catalog/units`, `/v1/catalog/categories`, `/v1/catalog/products`, `/v1/catalog/products/{id}`. Все маршруты требуют server-side session и membership. Tenant берётся из проверяемого `X-SIMA-Tenant-ID`; подмена query/body не меняет область.
- **Запись остаётся запрещена:** текущая схема CP-006/007 не содержит роли или матрицы действий. Мутационные API возвращают 403, а `sima_app` имеет только SELECT. Новые роли не создавались.
- Товарные изменения в доверенном tenant-контексте атомарно добавляют неизменяемую ревизию и CP-008 audit/outbox event. Физическое удаление товара запрещено.
- [API CI run 42082374324](https://github.com/Simplkz/SIMA/actions/runs/42082374324): strict lock/export, loopback Compose, ephemeral PostgreSQL, миграции upgrade → downgrade → re-upgrade, readiness и **58/58 tests PASS**.
- [Web CI run 42082374076](https://github.com/Simplkz/SIMA/actions/runs/42082374076): TypeScript PASS, Playwright **4/4 PASS**, production build PASS. Web-приложение пока не вызывает API; этот workflow подтверждает только существующий CP-009 shell.
- Первый API run [42081388218](https://github.com/Simplkz/SIMA/actions/runs/42081388218) выявил ошибки test harness/fixture cleanup; они исправлены и полный CI повторно прошёл в run 42082374324.
- Проверки проведены только в GitHub-hosted ephemeral окружении. Локальный запуск и hosted Preview не выполнялись. Нет merge в main, staging, production или публикации сайта.
- Следующий шаг: согласовать матрицу role/action для записи каталога в CP-007, затем реализовать проверяемые CRUD handlers/UI. До этого каталог read-only. CP-002 legal/retention review открыт; полный G0 остаётся **NOT PASSED**, реальные данные и пилот заблокированы.
