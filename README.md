# SIM — Smart Integrated Management

> **Переименование владельцем: SIMA → SIM (2026-11-07).** Проект называется Smart Integrated Management. Дорожная карта и технические решения, ранее записанные под именем SIMA 3.0, сохранены для прослеживаемости и как исходный технический baseline; старый адрес `Simplkz/SIMA` перенаправляется на `Simplkz/SIM`; это не означает, что все домены уже реализованы. Целевая последовательность M0–M7; M0 audit открыт, M1 synthetic Contract Foundation ведётся в feature-ветках. См. [ADR 0002](docs/adr/0002-sima-3.0-roadmap-supersession.md) и [M0 audit](docs/decisions/SIMA-3.0-M0-AUDIT-2026-11-06.md). Full G0: **NOT PASSED**; только synthetic data.

> **Brand audit (2026-11-07):** user-facing product copy uses SIM. Older SIMA wording is retained only in dated source/history, archived filenames and compatibility identifiers; active documentation marks those contexts.

## Infrastructure direction (2026-12-04)

The owner confirmed **KZ-only as a preliminary engineering baseline**, not a legal opinion or provider selection. A comparison of an on-premises server room in Kazakhstan and Kazakhstan data-center/cloud hosting is in [the CP-003 hosting note](docs/compliance/CP-003-HOSTING-OPTIONS-KZ-2026-12-04.md); use the [provider offer worksheet](docs/compliance/CP-003-PROVIDER-OFFER-WORKSHEET-2026-12-04.md) to collect comparable price, SLA, exact regions, subprocessors, deletion and recovery details. CP-002/CP-003 remain open; no provider or region has been verified and no deployment or hosted ZITADEL connection was made. Full G0 remains **NOT PASSED**; M2 Runtime remains **BLOCKED**.


> **M0 inventory update (2026-11-07):** CostPilot legacy tree codex/sima-foundation-20261105 (173 tracked files, exact head 22174943367aca3104a0e0ede43b4b475792382c) was compared with CostPilot main: 34 commits ahead/0 behind, 108 added and 27 modified paths. The detailed code/formula/schema/test/dependency disposition and deletion decision are in [M0 audit §10](docs/decisions/SIMA-3.0-M0-AUDIT-2026-11-06.md#10-расширенный-реестр-costpilot--sima-30-github-only-2026-11-07). No confirmed deletion candidates; no local copy, DB data, branches or files were deleted or inspected outside GitHub. CostPilot exact-commit CI [42005121843](https://github.com/Simplkz/CostPilot/actions/runs/42005121843) failed: 8 E2E passed, 11 failed; build skipped. SIM PR #15 remains draft/unmerged; inventory commit 67b8d81d996d590f8a9194ee176b824230f93f94 Web [run 42279833489: PASS](https://github.com/Simplkz/SIM/actions/runs/42279833489) verified TypeScript, Playwright 4/4 and production build; API was not triggered for docs-only changes. Full G0 **NOT PASSED**.

> **M1 Contract Foundation:** synthetic baseline подтверждён владельцем 2026-11-07. M1-2 на feature branch `codex/sima-3.0-m1-2-erp-contract-core-20261107` добавляет чистую runtime-нормализацию пяти типов через explicit trusted mappings. Тестируемый source head `86abedbc03c5f4e069d4b231fd985c1eaf1f732a`, draft [PR #16](https://github.com/Simplkz/SIM/pull/16). API [run 42295291474: PASS](https://github.com/Simplkz/SIM/actions/runs/42295291474): 151/151 tests (34 M1-2), lock/export, loopback Compose и ephemeral migration cycle. Web [run 42295291385: PASS](https://github.com/Simplkz/SIM/actions/runs/42295291385): TypeScript, Playwright 4/4, production build. M1-2 не подключает 1С, API, БД, авторизацию или запись; схема, permissions, роли и формулы не менялись. Full G0: **NOT PASSED**.
**SIM** — новый проект системы контроля импортных и локальных поставок, каталога, остатков и управляемого пополнения для рынка Казахстана. Это отдельный продуктовый кодовый базис; CostPilot остаётся legacy-источником, а не частью runtime этого репозитория.

## Исторический статус CP-фундамента до baseline SIM 3.0 (изначально SIMA 3.0)

Репозиторий содержит проектные документы SIM и FastAPI-каркас. API имеет `GET /health/live` и `GET /health/ready` с ограниченной TCP-проверкой PostgreSQL. CP-005 добавил начальную Alembic-схему identity и синтетические PostgreSQL-контракты; readiness не подтверждает credentials, схему или статус миграций. CP-006/007 реализуют provider-neutral проверку OIDC ID-токена, короткий серверный сеанс, tenant context и tenant-scoped RLS для identity-таблиц. CP-008 теперь включает append-only аудит, transactional outbox и one-shot dispatcher/handler contract. GitHub Actions [run 42066982373](https://github.com/Simplkz/SIM/actions/runs/42066982373) прошёл **47/47 синтетических тестов**, включая повторную доставку и изоляцию синтетической операции. Постоянный worker-процесс и доменные write handlers не подключены; отдельная feature-ветка `codex/sim-zitadel-oidc-20261109` добавляет browser OIDC flow с PKCE. Владелец сообщает, что Cloud-инстанс и OIDC-приложение созданы; точные настройки, MFA и hosted sign-in не проверялись. CP-010/011 read-only API реализованы только в unmerged feature stack. Проект не готов к пилоту или production.

Решение владельца разрешает только разработку и проверки с синтетическими данными в отдельной GitHub feature-ветке. Полный G0 не пройден; ограничения и открытые риски перечислены в [статусе реализации](docs/implementation-status.md).

## Current authentication work — ZITADEL OIDC

Feature branch `codex/sim-zitadel-oidc-20261109` builds a server-side Authorization Code + PKCE S256 browser flow on the existing FastAPI, identity/session store, tenant membership and RLS contracts. The app routes to ZITADEL only after server configuration; it does not offer demo access. See [integration design](docs/auth/zitadel-integration.md), [security controls](docs/auth/oidc-security.md), [tenant/role boundary](docs/auth/roles-and-tenants.md), and the [owner setup checklist](docs/auth/zitadel-owner-setup.md).

Verified non-secret provider settings: issuer `https://sim-dev-ukf4rh.eu1.zitadel.cloud` (Discovery HTTP 200 and exact issuer match); console shows `SIM Web` application type `Web`, response type `Code`, authentication method `Basic`, and grant type `Authorization Code`. On 2026-11-10, the exact Redirect URI `http://127.0.0.1:4173/api/auth/callback/zitadel` and Post Logout URI `http://127.0.0.1:4173/` were confirmed in Redirect Settings. After owner approval, Development Mode is enabled for this dev app and both loopback HTTP URIs display valid. No secret is stored or requested. The owner selected EU; CP-002/CP-003 remain open, so this does not approve hosted identity use. Local checks on worktree `fcb58d5` (not the PR head) passed 14/14 OIDC API tests, 3/3 synthetic loopback Playwright tests, and TypeScript. Production build passed with a temporary alternate output directory after the default `.next` path returned `EPERM`; the temporary config was reverted. These local checks do not verify hosted login, token exchange, or the exact PR SHA. No `.env` was created.

**Local availability smoke (2026-12-03):** on the separate local CP-009 checkout, `GET http://127.0.0.1:8000/health/live` returned HTTP 200 (`{"status":"ok"}`), `GET http://127.0.0.1:4173/` returned HTTP 200, and same-origin `GET http://127.0.0.1:4173/v1/auth/session` reached Uvicorn through the Next.js rewrite and returned HTTP 503 (`{"detail":"authentication_not_configured"}`). This confirms local service reachability and fail-closed session handling only; it does not verify OIDC login, callback, session creation, membership, or logout. The earlier connection-refused observation describes the prior environment and is superseded for this smoke check.

**Browser/type checks (2026-12-04):** the full Playwright suite was re-run with `PLAYWRIGHT_BROWSERS_PATH=0`: **36 passed, 3 skipped of 39, 2.0 min**, exit code 0; skips are the three dedicated FastAPI loopback checks, which require `SIMA_LOOPBACK_API_E2E=true` and a separate test API process. `npm.cmd run typecheck` passed (exit code 0). The first browser attempt without the browser-path variable failed before tests because Chromium was not found and is superseded by the passing run. Production build was not rerun while the existing dev server was using `.next`; prior standard build result remains recorded separately. No OIDC flow or real data was used.

**Dedicated loopback attempt (2026-12-04):** `uv 0.13.7` was installed only into the ignored local `apps/api/.venv` and successfully ran the locked Python 3.14.10/Uvicorn 0.54.0 environment. With the loopback flag enabled, the synthetic FastAPI process did start on `127.0.0.1:4174`. The Playwright process reused the already-served Next.js at `:4173`, whose rewrite reached a different API configuration: the synthetic dashboard check expected 200 and received 404; the anonymous session check expected 401 and received 503. The run reached all 39 test entries but hung during teardown; it was interrupted, so there is no successful runner summary. A second attempt with `CI=true` (which disables server reuse) stopped before tests because Playwright reported `http://127.0.0.1:4173 is already used`. Windows process inspection did not expose the owning process; no unknown process was terminated. In that attempt, the three loopback scenarios did not pass; a clean rerun required stopping the user-started Next.js on `:4173` and using the configured test API origin. No runtime code, API, or authorization behavior was changed.

**Harness follow-up after owner stop (2026-12-04):** after the owner confirmed Next.js stopped, process checks showed no Node/listener on `4173`/`4174`. A fresh `CI=true` run and a subsequent local run both remained in server startup without test output for more than the configured 120-second startup window; both test processes were interrupted, and no Playwright result is claimed. A manually launched Next.js reported `Ready`, but could not be reached from separate shell invocations. The Playwright config now forces a fresh Next.js whenever `SIMA_LOOPBACK_API_E2E=true` (`reuseExistingServer: false` in that mode only); ordinary local runs may still reuse the development server. TypeScript passed after this test-only config change. At that point the loopback scenarios were still unverified; see the successful owner-run below.

**Successful owner-run loopback verification (2026-12-04):** after stopping the prior Next.js, the owner ran the full suite from ordinary PowerShell with `PLAYWRIGHT_BROWSERS_PATH=0`, `SIMA_LOOPBACK_API_E2E=true`, `SIMA_API_ORIGIN=http://127.0.0.1:4174`, and `uv` from `apps/api/.venv`. The captured Playwright summary was **39 passed (1.1 min)**, including all three FastAPI loopback scenarios. The pasted output did not include the process exit code. This supersedes the earlier skipped/failed loopback attempts. No hosted OIDC, real data, or 1C was involved.

**Final local review (2026-12-04):** `git diff --check` and `npm.cmd run typecheck` passed. With no Node process and no listener on `:4173`, standard `npm.cmd run build` was attempted twice and both attempts failed at `EPERM: operation not permitted, mkdir 'apps/web/.next/server/app/workspace'`. Windows ACL showed Full Control for the current user; the target directory existed after the failed build, but this did not explain the failure. No config workaround was applied, and the exact EPERM trigger remains unknown. No `.env`, hosted OIDC, 1C, commit, push, or deployment occurred.

**Windows build follow-up (2026-12-04):** with Next.js stopped (no `node` process or listener on `4173`/`4174`), the standard `npm.cmd run build` completed successfully on Next.js 15.5.28 (exit code 0): compile, type validation, static pages **5/5**, and build traces all completed. The current user's ACL on `.next/server/app` was Full Control, the directory attributes were ordinary directories, and a temporary create/remove probe in that directory succeeded. The Defender operational log could not be read (`UnauthorizedAccessException`). The earlier `EPERM` did not reproduce; its exact trigger remains unknown. No `next.config.ts` change or `distDir` workaround was used. This result supersedes the earlier local build failures for the current verification; no `.env`, secrets, OIDC/1C, commit, push, or deployment occurred.

**CP-009 repeat verification (2026-12-04):** TypeScript passed (`npm.cmd run typecheck`, exit code 0). Full Playwright was run with one worker, Chromium from local `node_modules`, and synthetic FastAPI loopback enabled. Both the npm script and direct Playwright CLI printed `ok` for all **39/39 tests**, including all three loopback scenarios, but neither runner returned an aggregate summary or exit code after the last test; both were interrupted during the post-test hang, so this turn does not claim a clean runner PASS. With Next.js stopped and ports `4173/4174` free, standard `npm.cmd run build` failed (exit code 1) with `EPERM: operation not permitted, mkdir 'C:\Users\ecogr\Documents\Codex\2026-11-09\SIM\apps\web\.next\server\app\workspace'`. After failure the target and parent directories had ordinary Directory attributes and Full Control ACL for the current user; a separate create/remove probe passed. The Defender event log remained inaccessible. The cause is not confirmed; no build workaround or auth change was made.

On PR head `44df36a44b4c00d5c409654c569a37585dd83097`, API [run 42688391630](https://github.com/Simplkz/SIM/actions/runs/42688391630) and Web [run 42688391724](https://github.com/Simplkz/SIM/actions/runs/42688391724) failed before workflow steps; no tests or builds ran on that SHA. Local results listed above are separate and came from a divergent worktree. No secrets, real data, or `.env` were used. CP-007 stays read-only; Full G0 **NOT PASSED**, M2 Runtime **BLOCKED**. The branch-specific Vercel Preview exclusion remains enabled; no deployment occurred.

## Структура

- `apps/api/` — FastAPI-каркас, hash-pinned lock, конфигурация, Dockerfile, readiness/liveness и ASGI/unit tests.
- `compose.yaml` — loopback-only локальный PostgreSQL и API; `docker compose down` сохраняет именованный том.
- `docs/blueprint/` — исходные проектные материалы; часть исходных файлов сохраняет историческое имя SIMA.
- `docs/product-scope.md` — черновик паспорта R1.
- `docs/compliance/data-map.md` — начальная карта данных CP-002; требует повторной проверки для SIM.
- `docs/compliance/CP-002-CP-012-CURRENCY-REVIEW-PACKET.md` — официальные источники и checklist CP-002, approved CP-012 technical baseline и выбранный источник ISO 4217; CP-002 открыт, runtime file policy и caps не реализованы.
- `docs/adr/` — варианты стека и эксплуатации; инфраструктурный провайдер пока не выбран.
- `docs/domain/catalog-supplier-contracts.md` — CP-005 технические defaults каталога/поставщиков и tenant/legal entity isolation; синтетическая схема и read-only API реализованы в PR #6–#9, запись закрыта.
- `apps/web/` — responsive Next.js workspace; read-only API integration remains in draft PR #9 and requires server session/OIDC before data is shown.
- `docs/migration/costpilot-reuse-map.md` — что можно изучить для выборочного переноса из legacy.
- `docs/implementation-status.md` и `tasks/README.md` — статус и CP-этапы.
- `docs/compliance/G0-EVIDENCE-REGISTER-2026-11-06.md` — source-based карта сервисов и доказательных пробелов; не является professional sign-off.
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

GitHub Actions [run 42066982373](https://github.com/Simplkz/SIM/actions/runs/42066982373) на commit `9c3ad75916e6f57b14c5fc6874c4fd137e1ab165` прошёл lock/export, loopback-only Compose, ephemeral PostgreSQL, Alembic upgrade/downgrade/re-upgrade, readiness и **47/47 тестов**. Это повторный технический G1 recheck для реализованного synthetic CP-006–008 scope; запись и ограничения находятся в [G1 recheck](docs/decisions/G1-TECHNICAL-RECHECK-2026-11-05.md).

Полный sign-off остаётся открытым. Нет постоянного worker-процесса, настоящих доменных таблиц/команд/API и административной процедуры dead-letter retry; не проходили независимый security review и внешнее WORM-хранилище. OIDC provider, PKCE, MFA, приглашения и восстановление также не реализованы. CP-009 web-каркас реализован в PR #5; приложение не подключает OIDC, API или доменные записи. Full G0 остаётся NOT PASSED, поэтому реальные данные, пилот, staging и production запрещены.\n
## CP-009 — первый веб-каркас (2026-11-05)

Работа ведётся только в ветке `codex/sima-cp009-web-shell-20261105`; draft [PR #5](https://github.com/Simplkz/SIM/pull/5) основан на CP-008 ветке `codex/sima-cp008-audit-outbox-20261105`. Интерфейс в `apps/web` использует Next.js/TypeScript, тёмную navy-навигацию и фиолетовый акцент, адаптируется для телефона, содержит базовый RU/KZ-словарь, обзор, пустое состояние каталога, уведомление о не подключённом сервисе и доступное мобильное меню.

Кнопка SSO намеренно отключена. Ссылка на демонстрацию открывает только интерфейсный режим с двумя синтетическими вариантами организации; это не создаёт сессию, не подтверждает членство и не обращается к API. Переключение очищает только состояние формы поиска в текущей странице. На мобильном закрытая боковая панель исключена из клавиатурного обхода. Для каталога не выдуманы строки, поля, кнопки CRUD или метрики; доменная схема каталога и её формы не входят в CP-009.

GitHub Actions [run 42072296247](https://github.com/Simplkz/SIM/actions/runs/42072296247) на проверенном web commit `68ad70df879746ab44c075758df01d7ee7afabb5` прошёл: pinned Node/npm, `npm ci`, TypeScript, Chromium Playwright (**4/4 браузерных теста, 16.5 s**) и production build Next.js 15.5.28 (маршруты `/` и `/workspace` статически собраны). Первый запуск [42071577770](https://github.com/Simplkz/SIM/actions/runs/42071577770) обнаружил неоднозначные test selectors; исправления вошли в проверенный commit. Базовый CP-008 API run [42067443096](https://github.com/Simplkz/SIM/actions/runs/42067443096) ранее прошёл **47/47 тестов**. На этом CP-009 не изменял API.

Работа выполнена через GitHub API без локального checkout. GitHub Actions запускает приложение только внутри эфемерного runner; публичный web Preview не создавался. Для проверяемой пользователем ссылки потребуется отдельный согласованный шаг размещения. Не менялись `main`, staging, production, legacy CostPilot, реальные данные, платежи или OIDC provider. Full G0 остаётся NOT PASSED; реальные данные и пилот заблокированы.

Остаётся: выбрать/настроить OIDC provider и реализовать настоящий browser flow; подключить web к API через серверную проверку CP-006/007; согласовать доменный контракт каталога до таблиц/форм/CRUD; провести независимый security review и закрыть юридические, финансовые, privacy, hosting и recovery вопросы. Ни один UI-переключатель не заменяет серверную tenant authorization.
## CP-010 — каталог товаров (реализован, synthetic-only)

- Владелец подтвердил рекомендации 2026-11-05. Работа ведётся в feature-ветке `codex/sima-cp010-catalog-contract-20261105`, draft [PR #6](https://github.com/Simplkz/SIM/pull/6); merge не выполнялся.
- Миграция `0005_catalog`: tenant-категории/товары, справочник единиц, типизированные атрибуты, упаковки с точным NUMERIC количеством базовых единиц, product-level GTIN с checksum, composite FK и FORCE RLS.
- Товары и категории имеют неизменяемые ревизии, монотонный номер, archive/restore вместо физического удаления и транзакционную запись CP-008 audit/outbox после проверки текущего membership. Остаточные child-коллекции (упаковки/атрибуты) пока доступны приложению только для чтения; их версионируемые CRUD не реализованы.
- FastAPI read API: `GET /v1/catalog/units`, `/v1/catalog/categories`, `/v1/catalog/products`, `/v1/catalog/products/{id}`. Запрос требует server-side session/membership; клиентский tenant принимается только после серверной проверки. Чужой/неизвестный ID не раскрывает существование чужой записи.
- **Матрица CP-007 подтверждена владельцем 2026-11-05:** verified member читает свой tenant-каталог; все каталожные записи запрещены, новые роли не вводятся. `sima_app` имеет только SELECT, mutation endpoints отвечают 403.
- API CI [run 42084751141](https://github.com/Simplkz/SIM/actions/runs/42084751141): locked dependencies, loopback Compose, ephemeral PostgreSQL, migration upgrade/downgrade/re-upgrade, readiness; **60/60 unit/API/SQL tests passed**.
- Web CI [run 42084751170](https://github.com/Simplkz/SIM/actions/runs/42084751170): TypeScript passed, Playwright **4/4 passed**, Next.js production build passed. Это существующий CP-009 shell; интеграции каталога в UI нет.
- Проверки проходили в GitHub-hosted ephemeral окружении; локальные тесты и hosted Preview не запускались. Не затронуты main, staging или production. Полный G0 остаётся **NOT PASSED**, реальные данные и пилот заблокированы.
- Design будущих записей упаковок и характеристик без включения write доступов описан в [CP-007/010 permission & revision design](docs/domain/CP-007-CATALOG-PERMISSIONS-AND-REVISION-DESIGN.md). Назначение будущих grants, archive упаковки и правила смены схемы характеристик ещё требуют решения. После них — отдельный этап write API/UI; CP-002 правовая/retention проверка остаётся открытой.

## CP-011 — read-only API и веб-интеграция (synthetic-only)

Владелец подтвердил матрицу доступа CP-011. Миграции `0006_supplier_offers` и `0007_supplier_read_api` добавляют версии предложений и ограниченный API чтения. Каталог и поставщики подключаются в UI через серверно проверяемые контексты; все формы записи остаются закрыты.

- `GET /v1/auth/session` показывает только организации текущей серверной сессии. Пользователь выбирает tenant вручную; каждый запрос затем проходит через `GET /v1/tenant-context` и сессионную проверку API.
- `GET /v1/legal-entities` возвращает только legal entities с явным membership scope. Каталог/поставщики запрашиваются с выбранным `X-SIMA-Tenant-ID`; API проверяет membership повторно, а клиент не отображает ответ, если его tenant не совпадает с выбранным.
- Список поставщиков и версии предложений отображаются только для доступной legal entity. Суммы и валютные коды показаны как сохранены, без конвертации. Идентификаторы поставщиков и все операции записи скрыты/запрещены.
- Next.js принимает optional server-only `SIMA_API_ORIGIN` и проксирует `/v1/*` same-origin, чтобы HttpOnly session cookie с `SameSite=Lax` не требовал cross-origin браузерного доступа. В production разрешён только HTTPS; HTTP принимается только для loopback в режиме разработки.
- Без действительной сессии UI не показывает организации и бизнес-данные; тестовый вход или фиктивные организации не создаются. На дату исходного CP-009 shell browser OIDC ещё не был подключён; его реализация добавляется в отдельной ZITADEL feature-ветке, а hosted-конфигурация остаётся неизвестной.
- Синтетические Playwright route fixtures проверяют отсутствие данных без сессии, выбор tenant и legal entity, каталог/предложения, поиск и очистку, сброс данных при смене tenant, клавиатуру, мобильное меню и отсутствие горизонтальной прокрутки при ширине 390 px.
- API RLS fixtures теперь содержат не назначенную пользователю legal entity внутри его tenant и подтверждают, что роль приложения её не видит. Чужой tenant остаётся скрытым.

Проверки GitHub Actions на code head `25b01606329ff3af867561a5f61ef7213759d1d9`:

- Web [run 42227899062: PASS](https://github.com/Simplkz/SIM/actions/runs/42227899062): Node.js 26.13.0/npm 11.20.0, `npm ci`, TypeScript, Playwright **4/4**, Next.js 15.5.28 production build.
- API [run 42227898735: PASS](https://github.com/Simplkz/SIM/actions/runs/42227898735): locked dependencies/export, loopback-only Compose, PostgreSQL, Alembic upgrade → downgrade → upgrade, **75/75 unit/API/SQL tests**.
- Первый web run [42227139047](https://github.com/Simplkz/SIM/actions/runs/42227139047) нашёл TS-типы route matcher; следующий [42227350146](https://github.com/Simplkz/SIM/actions/runs/42227350146) нашёл ошибки тестового перехода между разделами/доступного имени мобильной кнопки. Исправления включены в `25b01606329ff3af867561a5f61ef7213759d1d9`; итоговый web run прошёл.
- Проверки выполнены только в GitHub-hosted CI. Локальный Windows запуск, реальный API с OIDC-сессией и hosted Preview не проверялись.

Код: ветка `codex/sima-cp011-web-readonly-20261106`, draft [PR #9](https://github.com/Simplkz/SIM/pull/9) stacked поверх draft PR #8. PR #6/#7/#8 проверены: все открыты и draft, GitHub показывал их mergeable/clean, review и inline-comment списки пусты. Рекомендация по merge — **отложить до независимого human review и явного владельческого одобрения**, затем пройти upstream-to-downstream: predecessor PR #5, далее **#6 → #7 → #8 → #9**, обновляя base/rebase дочерних веток и повторяя CI после каждого родителя. Никакой PR не слит.

Не реализованы: OIDC provider/browser flow, hosted deployment, каталог/поставщик CRUD, идентификаторы, импорт файлов, сравнение предложений, валютная конвертация и закупки. CP-002 и CP-003 открыты, полный G0 **NOT PASSED**; только synthetic data, реальные данные, пилот, staging и production остаются заблокированы.


## CP-001 synthetic controls and G0 evidence snapshot

Canonical arithmetic-only control inputs KZ-01, EA-01 and IM-01 are versioned as 1.0.0 in docs/decisions/CP-001-SYNTHETIC-CONTROL-CASES-2026-11-06.md and apps/api/tests/fixtures/cp001_control_cases.v1.json. Exact Decimal tests reconcile the conflicting EA-01/IM-01 values from the supplied examples. These are regression fixtures only, not approved tax/accounting rules or expert conclusions. The source-based processor/service map and remaining CP-001/002/003/DR/G0 evidence are recorded in docs/compliance/G0-EVIDENCE-REGISTER-2026-11-06.md. On initial evidence commit 3d9b384eb54ee8e6194531d82121a1705a2e15ae, API run 42232704907 passed 79/79 unit/API/SQL tests and the migration cycle; Web run 42232704962 passed TypeScript, Playwright 4/4, and Next.js production build. Full G0 remains NOT PASSED; provider selection, professional reviews, backups and restore evidence are still outstanding.


## CP-012a2 — read-only XLSX parser (synthetic-only)

Draft PR [#14](https://github.com/Simplkz/SIM/pull/14), branch `codex/sima-cp012-xlsx-parser-20261106`, is stacked on CSV parser PR [#13](https://github.com/Simplkz/SIM/pull/13). It adds bounded in-memory workbook inspection and explicit-sheet read-only iteration, with ZIP/XML preflight and validation of shared-string counts and references before openpyxl; no upload, storage, API, domain import, real files, or client data. Formula cells are reported without formula or cached value. The 100,000-data-row stress case is a test target, not a production limit.

On parser-fix commit `11a0749deb355b6e5001185a6bf82ded1580f4f9`, GitHub-hosted API [run 42262102868: PASS](https://github.com/Simplkz/SIM/actions/runs/42262102868) verified `uv lock --check`, locked sync and hash-pinned export with no diff, loopback-only Compose, ephemeral PostgreSQL migration upgrade/downgrade/re-upgrade, readiness, and **117/117 synthetic unit/API/SQL tests**, including 22 XLSX parser tests. Its stress line was `rows=100001 archive_bytes=1242334 elapsed_ms=27537.8 peak_traced_bytes=14475068`; 100,001 includes the header plus 100,000 synthetic data rows. This is a GitHub-hosted measurement, not a production limit. Web [run 42262102953: PASS](https://github.com/Simplkz/SIM/actions/runs/42262102953) passed TypeScript, existing-shell Playwright 4/4, and the Next.js production build; it is not a browser-based workbook test. Earlier candidate runs 42256121020 (test fixtures) and 42257045461 (duplicate lock entry) failed and were corrected; these final successful runs supersede them. No local Windows run was performed.

The official-library comparison and security constraints are recorded in [the CP-012 XLSX decision](docs/domain/CP-012-XLSX-PARSER-DESIGN.md). Full G0 remains **NOT PASSED**; file operations and hosted processing remain out of scope. No staging, production, Preview, or main changes were made.


## SIM 3.0 — текущая работа (исходное имя принятого baseline: SIMA 3.0)

Владелец принял `SIMA_3_0_Master_TZ.docx` v1.0 как целевой baseline. Текущий snapshot: head PR #14 `0efa9b6a9dd5d086d3f147535bc1a64d4ec256b1`; API run [42262769562](https://github.com/Simplkz/SIM/actions/runs/42262769562) и Web run [42262769615](https://github.com/Simplkz/SIM/actions/runs/42262769615) прошли. PR #14 остаётся draft, не слит; M0 audit ведётся отдельной веткой поверх этого проверенного snapshot.

Roadmap M0–M7 и инвентаризация текущего кода приведены в [ADR 0002](docs/adr/0002-sima-3.0-roadmap-supersession.md) и [M0 audit](docs/decisions/SIMA-3.0-M0-AUDIT-2026-11-06.md). Первичная inventory API routes, migrations и test map по GitHub tree выполнена и записана в M0 audit. Подробная карта зависимостей компонентов, миграционный/rollback план, независимый review и G0 доказательства остаются открытыми. Никакие модули или данные не удалены. M0 Web run [42272874303](https://github.com/Simplkz/SIM/actions/runs/42272874303) прошёл на commit `b4fb1d9453a2e54e26385ac0ed47f3b1ab866ced`: TypeScript, Playwright 4/4, production build. API workflow на документационный diff не запускался.


## SIM 3.0 M1-2 — чистая проверка ERP-контракта

Ветка `codex/sima-3.0-m1-2-erp-contract-core-20261107` создана от подтверждённого M1 head `f04dff6134cff1b98f4285bb0632228b621358f8`. Реализованы стандартнобиблиотечные pure normalizers для номенклатуры, складов, физических остатков, строк продаж и строк возвратов. Тесты используют только `apps/api/tests/fixtures/erp_read_contract.v1.json` и вызывают runtime-функции, а не отдельный test oracle.

Контракт берёт tenant/source instance только из доверенного контекста, разрешает legal entity/product/warehouse/original-sale только через явные source mappings, не объединяет записи по SKU/коду/имени, сохраняет opaque revisions и source measures, не вычисляет свежесть и не выбирает current revision. Остатки остаются тремя независимыми nullable quantities; продажи и возвраты остаются отдельными событиями. Неизвестные unit/status/link/version cases имеют явные quality/error состояния. Ошибки не включают содержимое payload.

M1-2 не создаёт адаптер 1С, авторизацию, API, persistence, синхронизацию или outbox. Не менялись схема, миграции, RLS, роли, permissions, зависимости, финансовые поля и формулы. Ни реальные/клиентские данные, ни hosted-сервисы, Preview, staging или production не подключались. Full G0 остаётся **NOT PASSED**.

Текущий head и GitHub Actions:

- Тестируемый кодовый commit: `86abedbc03c5f4e069d4b231fd985c1eaf1f732a`.
- API [run 42295291474: PASS](https://github.com/Simplkz/SIM/actions/runs/42295291474): **151/151 tests**, включая 34 M1-2; dependency lock/sync/export, loopback Compose, ephemeral PostgreSQL migration up/down/up и readiness.
- Web [run 42295291385: PASS](https://github.com/Simplkz/SIM/actions/runs/42295291385): TypeScript, Playwright **4/4**, Next.js production build.
- API pre-fix [run 42294973733](https://github.com/Simplkz/SIM/actions/runs/42294973733) had one failing test comparing absent revision keys; fixed test and rerun passed. No local test was run.
- Непроведённые проверки runtime-интеграции, членства/RLS через этот модуль и настоящего входа в 1С не заявляются.

Перед M2 нужны точная версия/сборка 1С:УТ KZ и технический владелец; подтверждённые объекты, статусы, регистр остатков, source mappings; revision/cursor/tombstone правила; freshness/clock-skew пороги; решения CP-002 и CP-003, включая обработку и хранение данных, инфраструктуру, резервирование и восстановление. Полная матрица и ограничения приведены в [M1 contract proposal §9](docs/domain/M1-1C-READ-CONTRACT-PROPOSAL.md#9-m1-2--чистое-ядро-контракта-synthetic-only).


## M2 — подготовка к адаптеру 1С

Ветка `codex/sima-3.0-m2-1c-readiness-20261107` добавляет только [readiness checklist](docs/domain/M2-1C-ADAPTER-READINESS.md): worksheet для точной версии 1С:УТ KZ, поддерживаемого интерфейса, источников пяти M1-типов, identity/entity mappings, ревизий/cursors, полноты snapshots, свежести, CP-002 и CP-003. Пустые значения намеренно отмечены как **Unknown**, без предположений.

**Это не адаптер и не разрешение на M2.** Нет 1С-среды, подключения, файлового обмена, credentials, API, сохранения, синхронизации или клиентских данных. Simplkz назначен accountable техническим владельцем интеграции; квалификация 1С-исполнителя и тестовая среда пока не подтверждены. Квалифицированные правовой/финансовый review и CP-002/003 остаются открыты. Web [run 42352382871: PASS](https://github.com/Simplkz/SIM/actions/runs/42352382871) на commit `4a2543f1cc775bf27b28724224478587bfb72e7b`: TypeScript, Playwright **4/4**, production build. API workflow не запускался для документационного diff. Full G0 — **NOT PASSED**. Никаких изменений main, staging, production или Preview.


## M2 readiness update — Kazakhstan 1C versions and accounting source (2026-11-07)

Official public sources establish historical edition checkpoints, not every maintenance build. UT KZ lines verified: 2.2, 3.0 (2011), 3.1/3.2, and 3.4 (2019); Accounting KZ: 2.0 and 3.0 (2014). Public release examples at research time: UT 3.4.5.21 (2026-07-09) and Accounting 3.0.75.1 (ITS notice 2026-10-14). These are **proposed test targets**, not installed customer versions. No complete patch-by-patch release inventory is claimed because the official update catalog can require a support login. Sources: [UT 3.0 release](https://1c.kz/news/detail/88843/), [UT 3.4 release and transition requirements](https://1c.kz/news/detail/129595/), [UT 2.2 support end](https://1c.kz/news/detail/162107/), [UT 3.4.5.21 release](https://1c.kz/kz/news/detail/175179/), [Accounting 3.0 release](https://1c.kz/news/detail/89539/), [ITS release notice 3.0.75.1](https://its.1c.kz/news/news/list).

The recommended scope adds Accounting KZ as a **separate read-only source**. UT remains the proposed operational source for nomenclature, warehouses, balances, sales and returns; Accounting may provide separately scoped accounting facts only after a field-level contract and CP-002 review. Do not merge records by names/SKUs/codes or automatically run the native bidirectional UT↔Accounting exchange. Vendor materials document exchange for specific version pairs, not yet the proposed 3.4.5.21 + 3.0.75.1 pair ([2.2.16/3.0.12 example](https://1c.kz/news/detail/92280/), [3.4.5.16/3.0.68.1 exchange-rule notice](https://1c.kz/news/detail/172036/)).

For a first synthetic external read test, the selected baseline is platform REST/OData with separate least-privilege read-only principals and explicit published-object allowlists. OData is capable of writes, so verify write denial; the interface name alone is not a security boundary ([1C REST/OData overview](https://v8.1c.ru/platforma/rest-interfeys/), [ITS warning](https://its.1c.kz/db/content/edtdoc/src/topics/t000419.html)).

Accountable technical owner for this integration track: **Simplkz**, designated by the project owner on 2026-11-07. This does not attest 1C certification or server-administration skills. Test target: two isolated empty synthetic infobases (UT 3.4.5.21 and Accounting 3.0.75.1) on platform builds confirmed compatible by the vendor. The official UT demo is a possible reference sandbox ([demo](https://demo.1c.kz/trade/)); no paired test environment, license, access or exact platform build has been verified. M2 runtime work remains blocked; no adapter or synchronization is implemented. Full G0 remains **NOT PASSED**.


## SIM 3.0 M1-3 — изоляция идентичности источников (synthetic-only)

Добавлен отдельный runtime contract-тест на ветке codex/sima-3.0-m1-3-source-identity-20261107: один синтетический payload нормализуется в двух доверенных контекстах источников — условных УТ и Бухгалтерии. Внешний ID, код и непрозрачная ревизия одинаковы; source-instance и явный legal-entity mapping различаются. Проверяется, что исходная запись и tenant сохраняют свои значения, а source instance, legal-entity scope и idempotency key не сливаются.

Тест защищает контракт от автоматического объединения по совпадающим идентификаторам. Он не проверяет реальные правила 1С, подключение, авторизацию, адаптер, сохранение или reconciliation. Общий товар между источниками потребует отдельного явного mapping и ревью; совпадение кода, имени или SKU таким mapping не является. Изменений схемы, API, прав, миграций, формул или интеграций нет. Используются только synthetic fixtures; Full G0 остаётся **NOT PASSED**. Результаты CI будут записаны только после завершения Actions для итогового commit SHA.


## M1-3 source identity test — CI result

Draft [PR #18](https://github.com/Simplkz/SIM/pull/18), branch `codex/sima-3.0-m1-3-source-identity-20261107`, is stacked on the M2 readiness branch and remains unmerged. On source head `462f22eb9c78d2425fc6fce1aeca05f41cee6508`, GitHub Actions passed: API [run 42358201959](https://github.com/Simplkz/SIM/actions/runs/42358201959) completed dependency lock/sync/export, loopback-only Compose, PostgreSQL migration cycle, and **152/152 synthetic tests**, including **35 M1 contract tests**; Web [run 42358201870](https://github.com/Simplkz/SIM/actions/runs/42358201870) passed TypeScript, Playwright **4/4**, and production build. No local run or actual 1C integration was performed. No schema/API/permission/formula change, main update, Preview, staging, or production deployment. Full G0 remains **NOT PASSED**.


## M1-4 — ручное сопоставление номенклатуры между источниками (synthetic-only)

Добавлен чистый контракт явной связи одной source-записи из УТ и одной source-записи из «1С:Бухгалтерии» с отдельно переданным canonical product ID. Он сохраняет обе source ID, opaque revisions и legal-entity scope. Совпадение SKU, кода, имени, штрихкода или ревизии не создаёт связь автоматически. Активная связь допускает только один mapping на source identity (tenant + source instance + source record ID); ревизия хранится как evidence и не создаёт новую номенклатуру.

Исправление ошибочной связи добавляет revoke event с reason code, не переписывая исходный link event; после отзыва можно добавить отдельную корректирующую связь с новым mapping/event ID. Проверяются tenant mismatch, несовпавшие или отсутствующие trusted legal-entity aliases, конфликты активных связей, повторные ID, некорректная история и попытки повторного отзыва.

Это pure in-memory контракт с синтетическими данными. Он не проверяет полномочия actor, не сохраняет историю и не создаёт БД, API, адаптер, синхронизацию или интеграцию с 1С. Нужны отдельные решения о праве создавать/отзывать mappings, подтверждении вторым пользователем, конкурентной записи, retention и жизненном цикле canonical product. Full G0 остаётся **NOT PASSED**; реальные данные и 1С не подключались. Результаты CI будут добавлены по итоговому SHA.


### M1-4 проверки

Для source head `71e3b0b92ff4b82dc25779908b2823d449feda2c` GitHub Actions прошёл: API [run 42360183989](https://github.com/Simplkz/SIM/actions/runs/42360183989) — **166/166** synthetic unit/API/SQL tests, lock/sync/export, loopback-only Compose и миграционный цикл; Web [run 42360183983](https://github.com/Simplkz/SIM/actions/runs/42360183983) — TypeScript, Playwright **4/4**, production build. Тесты GitHub-hosted; локальный запуск и подключение 1С не выполнялись. Draft PR [#19](https://github.com/Simplkz/SIM/pull/19) не слит. Full G0 — **NOT PASSED**.


## M1-5 — конфликты и повторные решения о сопоставлении

При проверке M1-4 обнаружен пробел: последовательная валидация уже созданной связи отклоняла конфликт, но две независимо построенные на одном старом снимке истории связи могли объединиться в историю с двумя активными связями для одного source product. В чистом replay добавлена повторная проверка уникальности source identity среди активных записей; конфликтующая собранная история теперь завершается content-free ошибкой.

Синтетические тесты проверяют конкуренцию по каждой стороне сопоставления, два решения от одной исходной версии истории, конкурирующие исправления после отзыва и сохранность исходных событий/ревизий при отзыве. Конкурирующие кандидаты по отдельности допустимы, объединённый журнал отклоняется. Это не решает параллельную запись в постоянное хранилище: если появится persistence, потребуется отдельная атомарная уникальность/транзакционный контракт.

Изменены только чистая in-memory проверка и synthetic tests; нет БД, API, авторизации, адаптера, подключения к 1С или изменения формул. CI для новой ветки будет указан после завершения проверок. M1-4 Web run 42360391238 для SHA `02a4c0d0ff9dffc9d66933ca01d50c28aaf5025f` проверяется отдельно. Full G0 остаётся **NOT PASSED**.


### M1-5 проверки и M1-4 Web CI

Для M1-5 code-head `93722abdf34dcb3a22bea3d40e69b6186797010b` API [run 42360864986](https://github.com/Simplkz/SIM/actions/runs/42360864986) прошёл: **169/169** synthetic unit/API/SQL tests, lock/export, loopback Compose и цикл миграций. Web [run 42360865016](https://github.com/Simplkz/SIM/actions/runs/42360865016) прошёл TypeScript, Playwright **4/4** и production build. Запрошенный Web CI M1-4 для точного SHA `02a4c0d0ff9dffc9d66933ca01d50c28aaf5025f` завершился успешно: [run 42360391238](https://github.com/Simplkz/SIM/actions/runs/42360391238). Это GitHub-hosted проверки; локальный запуск и подключение 1С не выполнялись. Draft PR [#20](https://github.com/Simplkz/SIM/pull/20) не слит. Full G0 — **NOT PASSED**.


## M1-6 — процесс подтверждения ручной связи (предложение)

Для будущей записи предлагается такой UX-контракт: пользователь вручную выбирает две source-записи и существующий canonical product; система показывает tenant, legal-entity scope, source instance, ID и ревизии обеих записей и целевой товар; после явного подтверждения сервер заново проверяет scope, ревизии, конфликты и актуальность предпросмотра. Если состояние изменилось, подтверждение отклоняется, и пользователь сверяет обновлённый предпросмотр.

Отзыв требует выбора кода причины и отдельного подтверждения конкретной связи. Исходное событие не удаляется: сервер добавляет revoke event со snapshot прежней связи, actor из доверенной сессии и серверным временем. Исправленная связь создаётся как новое событие с новым ID. Actor и время не должны приниматься из клиентского payload; повтор той же команды обрабатывается идемпотентно, а повтор ID с иным содержимым отклоняется.

Для защиты от одновременных решений будущая запись должна атомарно перепроверять обе source identity и ожидаемую версию истории, с уникальностью активной связи по каждому источнику. Проигравший конкурентный запрос получает stale/conflict и должен повторить просмотр и подтверждение.

Это только дизайн. CP-007 по-прежнему read-only; не определены полномочия на запись, необходимость второго проверяющего, утверждение canonical/legal-entity mappings, хранение аудита и точный механизм транзакционной сериализации. Предлагаемые reason codes и retention требуют CP-002 review. В M1-6 не добавлены код, API, схема, роли, миграции или интеграция. Full G0 — **NOT PASSED**.


## M1-7 — контракты предпросмотра и подтверждения (synthetic-only)

Добавлены чистые contract-функции и синтетические тесты будущего подтверждения. Предпросмотр привязан к snapshot ручного mapping и непрозрачной версии истории. Проверяются устаревший preview, повтор команды с теми же ID и содержимым, повтор ID с изменённым содержимым, запрет actor/time в недоверенном payload, attribution отдельно от payload и конфликт активной связи.

Функция возвращает только проверенный intent или маркер повтора; она не применяет связь, не записывает receipt и не меняет состояние. Это не авторизация: trusted attribution — аргумент контракта для теста, источник доверия в runtime не реализован. CP-007 остаётся read-only; API, БД, схема, миграции, роли, адаптер и 1С не добавлялись.

Пакет решений по G0 и ручному сопоставлению см. [SIMA-3.0-G0-MAPPING-OWNER-DECISION-PACKET-2026-11-07.md](docs/decisions/SIMA-3.0-G0-MAPPING-OWNER-DECISION-PACKET-2026-11-07.md). Он разделяет рекомендации и требуемые доказательства; правовое, налоговое и инфраструктурное подтверждение не заявляется. Full G0 остаётся **NOT PASSED**.


### M1-7 проверки

На code-head `9503ed445891f456c299a5717a1dc898ded494cb` API [run 42373811476](https://github.com/Simplkz/SIM/actions/runs/42373811476) прошёл **177/177** synthetic unit/API/SQL tests, lock/export, loopback Compose и миграционный цикл. Web [run 42373811459](https://github.com/Simplkz/SIM/actions/runs/42373811459) прошёл TypeScript, Playwright **4/4** и production build. Первоначальный API run [42373658250](https://github.com/Simplkz/SIM/actions/runs/42373658250) завершился SyntaxError из-за буквальной последовательности `\\n` в тестовом helper; helper исправлен, последующий полный API suite прошёл. Тесты GitHub-hosted; локальный и реальный 1С запуск не выполнялись.

## Сбор недостающих G0-доказательств

Подготовлена [форма сбора доказательств и решений владельца](docs/compliance/G0-EVIDENCE-COLLECTION-WORKSHEET-2026-11-07.md). Она отделяет подтверждённые по исходникам факты от документов, которые должны предоставить квалифицированные reviewers, владельцы инфраструктуры и администратор 1С. При первоначальной подготовке формы новые решения и подписанные заключения ещё не были получены; последующие ответы владельца от 2026-11-07 записаны ниже, а фактологические поля остаются открытыми. Не помещать секреты, реальные клиентские данные, credentials или неотредактированные конфиденциальные документы в GitHub. Full G0 остаётся **NOT PASSED**.

### Уточнение подтверждений владельца для CP-007

Подтверждённый CP-007 read-only baseline сохраняется: без сессии/membership — отказ; участник читает только каталог своей организации; изменения запрещены; новые роли не добавляются. В ответе от 2026-11-07 владелец также утвердил принцип второго независимого подтверждающего и governance legal-entity mappings. Это будущие принципы, не разрешение на запись. Ответы даны в чате; в PR #22 нет owner comments/reviews. Оставшиеся решения и внешние доказательства перечислены в worksheet. Подробный перечень материалов и безопасных ссылок — в [форме сбора G0-доказательств](docs/compliance/G0-EVIDENCE-COLLECTION-WORKSHEET-2026-11-07.md). Full G0 остаётся **NOT PASSED**.

### Решения владельца — 2026-11-07

Владелец подтвердил принцип второго независимого подтверждающего и утвердил предложенный governance для legal-entity mappings. Эти решения задают будущую политику: они не выдают права записи и не включают approval-flow. Audit retention отложен до заключения юриста; юрист и бухгалтер/налоговый специалист пока не назначены; нужность таможенной экспертизы пока неизвестна. Для 1С указана роль «владелец/администратор», но фактическая среда не подтверждена. Нужные доказательства перечислены в [G0 worksheet](docs/compliance/G0-EVIDENCE-COLLECTION-WORKSHEET-2026-11-07.md). Full G0 остаётся **NOT PASSED**.


### M2 owner-evidence reconciliation (2026-11-07)

The owner’s response “1С-среда: владелец/администратор” assigns responsibility; it does not confirm an installed or accessible test infobase. UT KZ 3.4.5.21 and Accounting KZ 3.0.75.1 remain publicly researched proposed targets, not reported installation versions. No exact platform build, published REST/OData object/method list, read-only grant evidence, or negative write-test result has been provided. M2 runtime stays **NOT STARTED**; the exact owner evidence request is in the [readiness worksheet](docs/domain/M2-1C-ADAPTER-READINESS.md#owner-provided-facts-versus-environment-evidence-checked-2026-11-07).


## M2 Synthetic Integration Core — проверка и evidence readiness (2026-11-07)

В draft PR [#26](https://github.com/Simplkz/SIM/pull/26), ветка `codex/sim-m2-synthetic-core-20261107`, реализовано синтетическое интеграционное ядро на M1-контрактах: simulator, mapping/validation, атомарная in-memory full/delta синхронизация, opaque checkpoints, ограниченные retries, idempotency/conflict detection, reconciliation без удаления отсутствующих строк, freshness/quality monitoring и opt-in API под существующей проверкой сессии и tenant context. Флаг API по умолчанию выключен и разрешён только в development/test.

Проверенный код и тесты: SHA `5e5a6f40d459d4a1029a35714bb9fc2efc99dd90`. GitHub Actions на этом SHA:
- [API run 42396756557: PASS](https://github.com/Simplkz/SIM/actions/runs/42396756557): locked dependency check/sync/export, loopback-only Compose/PostgreSQL, Alembic upgrade/downgrade/re-upgrade и **200/200** Python unit/API/contract tests — PASS.
- [Web run 42396756495: PASS](https://github.com/Simplkz/SIM/actions/runs/42396756495): TypeScript — PASS; Playwright — **4/4**; production build — PASS.

**SYNTHETIC TESTED:** только локальный simulator, синтетическая фикстура, M1 normalizers, tenant-isolated in-memory state и opt-in test/dev API. Freshness и порядок непрозрачных версий остаются Unknown; строки, отсутствующие в full snapshot, только отмечаются и не удаляются.

**EVIDENCE VERIFIED:** новых доказательств установленной 1С-среды в этой работе не получено.

**UNKNOWN:** точные builds платформы и обеих конфигураций; две изолированные синтетические базы; опубликованные version-specific REST/OData объекты и методы; read-only grants и отрицательные create/update/delete проверки; решения CP-002/CP-003 и восстановительные измерения.

**BLOCKED:** M2 runtime adapter, любое подключение к 1С, клиентские/реальные данные, hosted processing и полный G0. Full G0 остаётся **NOT PASSED**. PR #23–#26 не сливались; main, Preview, staging и production не менялись.


## M2 sync failure atomicity — synthetic regression follow-up

Draft PR [#28](https://github.com/Simplkz/SIM/pull/28) adds two regression tests after an initial successful sync. A subsequent full sync that stages an earlier page then fails validation must preserve the previously committed records and checkpoint. A delta sync that stages one page then rejects a later row with no source revision must also preserve prior records, checkpoint, and last-success time.

These tests exercise only the in-memory synthetic core. They do not change sync behavior, persist records, connect to 1C, or verify a real ERP runtime. CI status for the branch head is tracked in PR #28. Full G0 remains **NOT PASSED**.


### M2 atomicity regression verification — 2026-11-07

On code/test SHA `1f15450387de6ebda52622f366a08ede65420b97`, GitHub Actions passed: [API run 42402500327](https://github.com/Simplkz/SIM/actions/runs/42402500327) — lock/export checks, loopback-only Compose/PostgreSQL, Alembic cycle, **203/203 Python tests**; [Web run 42402500459](https://github.com/Simplkz/SIM/actions/runs/42402500459) — TypeScript, Playwright **4/4**, production build. The API suite includes two added failure-after-checkpoint regressions. CI is synthetic only; it does not verify a 1C runtime. Full G0 remains **NOT PASSED**.


## M2 delta retry diagnostics — synthetic follow-up

Internal review of the M2 sync core found an off-by-one inconsistency: when delta fetch retries were exhausted, the run diagnostic counted all attempts instead of retries. The full-sync path already reports retries consistently. The feature branch `codex/sim-m2-retry-diagnostics-20261107` aligns delta diagnostics and adds a synthetic case where delta page one is staged, the next page exhausts retries, and existing records, checkpoint and last-success time must remain intact. The test also checks that failure monitoring retains safe counts/error metadata without source identifiers or row contents. GitHub Actions results are tracked on the branch PR; no real 1C verification. Full G0 remains **NOT PASSED**.


### M2 retry diagnostic verification — 2026-11-07

Code/test SHA `97808e01de1a7db67f8a5fd8b7a08f66f7219655`: [API run 42403640112: PASS](https://github.com/Simplkz/SIM/actions/runs/42403640112), lock/export, loopback-only Compose/PostgreSQL, Alembic cycle and **204/204 Python tests**; [Web run 42403640037: PASS](https://github.com/Simplkz/SIM/actions/runs/42403640037), TypeScript, Playwright **4/4**, production build. These are synthetic GitHub Actions checks only; no 1C runtime was tested. Full G0 remains **NOT PASSED**.


## M2 concurrent synthetic sync calls

The feature branch `codex/sim-m2-concurrent-sync-20261108` adds deterministic barrier-started tests for four concurrent identical full syncs and four concurrent delta syncs after a successful baseline. The checks require a single set of full-snapshot records, only one inserted delta version, one checkpoint advance per group, and a distinct retained diagnostic run for every call. These are in-memory simulator tests; sync implementation, API, persistence and permissions are unchanged. No real 1C runtime is involved. Full G0 remains **NOT PASSED**.


## M2 concurrent synthetic sync verification (2026-11-08)

Code/test SHA `f81154ad555ad9fa5f703c8274c528c362b04f31`: API [run 42405429015: PASS](https://github.com/Simplkz/SIM/actions/runs/42405429015), including lock/export checks, loopback-only Compose/PostgreSQL, Alembic cycle, and **206/206 Python tests**; Web [run 42405429117: PASS](https://github.com/Simplkz/SIM/actions/runs/42405429117), including TypeScript, Playwright **4/4**, and production build. The two new tests synchronize four identical full-sync or delta-sync calls at a barrier and verify single logical publication/checkpoint advancement plus one retained diagnostic per call. They use the in-memory synthetic engine only. No confirmed sync defect was found and behavior was not changed. PR #30 remains draft; latest documentation-only head CI is tracked on [PR #30](https://github.com/Simplkz/SIM/pull/30). No real 1C, user data, Preview, staging or production. Full G0 remains **NOT PASSED**.


## M2 mixed full/delta concurrency — synthetic verification

The contract is recorded in [M2 mixed sync concurrency contract](docs/domain/M2-MIXED-SYNC-CONCURRENCY-CONTRACT.md). It defines per-engine serialized order, delta's use of the cursor after acquiring the lock, and an opaque-token-safe no-rewind rule for replaying the same committed snapshot after a delta has advanced its cursor. Different snapshot IDs remain unordered until a source-specific contract exists.

The deterministic mixed-order test exposed a confirmed bug: on test SHA `8a2b1bbd3f6f7bd56f86a527dfe282082c3072f5`, API [run 42407620058](https://github.com/Simplkz/SIM/actions/runs/42407620058) ran 207 tests and failed one assertion in the delta-then-full subcase; replaying the same snapshot rewound the cursor and reported a second checkpoint advance. The fix preserves the current opaque delta cursor when a successfully validated full sync replays the already committed snapshot ID. It does not compare cursor strings or infer ordering for different snapshot IDs.

Fixed code/test SHA `b6214efa09306d95b8ba44b9e76aa038c193bd47`: API [run 42407779096: PASS](https://github.com/Simplkz/SIM/actions/runs/42407779096), **207/207 Python tests**, lock/export checks, loopback-only Compose/PostgreSQL, and Alembic cycle. Both forced mixed orders finish at the fixture's cursor 002, with one new delta revision and retained per-call diagnostics. Final documentation-head CI is linked from [draft PR #31](https://github.com/Simplkz/SIM/pull/31). Synthetic in-memory only; no real 1C. CP-007 remains read-only. Full G0 remains **NOT PASSED**.


## M2 mixed sync failure/success verification

The mixed failure/success contract and two deterministic event-gated orderings are recorded in [M2 mixed sync concurrency contract](docs/domain/M2-MIXED-SYNC-CONCURRENCY-CONTRACT.md). A full call fails after staging a page before a queued delta succeeds; in the reverse case, delta stages a page and exhausts retries before a same-snapshot full replay succeeds. Tests inspect the records/checkpoint/last-success state at the queued call's first fetch and verify both run diagnostics are retained.

The first test run on SHA `8d360550eaf47a5bff3a2ebcbe725058138b6a7e` ran 209 cases and failed one assertion because the test expected a generic validation code; the existing normalizer correctly returns `source_revision_required_for_sync`. No state-preservation assertion failed and no implementation defect was found in this slice. After correcting the expected content-free code, API [run 42409462271: PASS](https://github.com/Simplkz/SIM/actions/runs/42409462271) on code/test SHA `1e891f87873027c9a63cc0a2dd2e158adddb2b3c`: **209/209 Python tests**, lock/export checks, loopback-only Compose/PostgreSQL, and Alembic cycle. Final documentation-head verification is linked from draft [PR #32](https://github.com/Simplkz/SIM/pull/32).

Synthetic in-memory only; no sync behavior changed in this step. CP-007 remains read-only, no 1C was connected, and Full G0 remains **NOT PASSED**.


## M2 mixed sync outcome matrix — completed combinations

The final two mixed full/delta combinations are specified in [the concurrency contract](docs/domain/M2-MIXED-SYNC-CONCURRENCY-CONTRACT.md) before their tests:

- **Full succeeds → Delta fails:** the successful full replay establishes state; the queued delta stages its first page and exhausts retries. The failure preserves the full snapshot's records, checkpoint and last-success metadata, publishes no staged revision, and keeps both diagnostics.
- **Delta succeeds → Full fails:** delta commits one revision and advances its cursor; the queued full fails validation after staging a page. The failure preserves the delta revision, cursor and last-success metadata, publishes no full staging, and keeps both diagnostics.

The tests force each order with events and inspect state immediately before the queued call fetches. Code/test SHA `184bd9b36ff79cc8863b93cbe005aed8e9dc44b2`: API [run 42411141065: PASS](https://github.com/Simplkz/SIM/actions/runs/42411141065), **211/211 Python tests**, lock/export, loopback-only Compose/PostgreSQL and Alembic cycle. Final documentation-head results are linked from draft [PR #33](https://github.com/Simplkz/SIM/pull/33).

Only synthetic test coverage and documentation changed in this step; no sync behavior change was needed. No 1C, no CP-007 changes, and Full G0 remains **NOT PASSED**.


## M2 concurrent tenant isolation — synthetic verification

The contract is specified in [Concurrent tenant isolation](docs/domain/M2-MIXED-SYNC-CONCURRENCY-CONTRACT.md). The test obtains two separate engines/simulators from the synthetic registry and starts their mixed calls together at a barrier. Tenant A completes a full replay then has delta fail after staging; it remains at five baseline records/cursor 001 with its own full-success and delta-failure diagnostics. Tenant B completes delta then a full replay; it has six records/cursor 002 and its own diagnostics. Assertions verify every normalized row retains the expected tenant ID, state/checkpoint/last-success are read from the corresponding engine, and run histories remain tenant-local. Run IDs are treated as engine-local.

Two initial CI attempts exposed test expectation mistakes, not sync defects: [run 42412625622](https://github.com/Simplkz/SIM/actions/runs/42412625622) compared the full checkpoint timestamp to the older baseline after a successful full replay; [run 42412840336](https://github.com/Simplkz/SIM/actions/runs/42412840336) expected the prior last-success timestamp after a later successful full replay. Both were corrected without implementation changes. Code/test SHA `bce39d975d8d127284cfce56fb809eaccf7d03a2`: API [run 42413123347: PASS](https://github.com/Simplkz/SIM/actions/runs/42413123347), **212/212 Python tests**, lock/export, loopback-only Compose/PostgreSQL and Alembic cycle. Final documentation-head CI is linked from draft [PR #34](https://github.com/Simplkz/SIM/pull/34).

This is in-memory synthetic isolation coverage, not a database/RLS or 1C integration test. No implementation behavior changed; CP-007 remains read-only and Full G0 remains **NOT PASSED**.


## M2 — одинаковые локальные run ID между tenant (synthetic-only)

Контракт уточняет: run ID счётчик ведётся каждым in-memory engine отдельно. Совпадающий run ID в двух tenant ожидаем; диагностика адресуется только внутри trusted tenant/engine context и остаётся в отдельной истории. Тест запускает tenant A и B синхронно: оба получают одинаковые локальные ID, но для этих ID сохраняют собственные режимы, статусы и timestamps. Это проверяет только память синтетического симулятора, не БД/RLS.

Код/тесты проверены на SHA `988053c8d55a7c72771865383786534c951e482a`: API Actions [run 42416832481: PASS](https://github.com/Simplkz/SIM/actions/runs/42416832481). Никакой дефект реализации не подтверждён; изменились контракт, тесты и документация. PR #35 открыт в draft поверх PR #34. PR #26–#35 остаются open/draft; Full G0 — **NOT PASSED**. Нет подключения к 1С, реальных данных, изменений CP-007/ролей/схемы/permissions, main или удалённых сред.

Final doc-head Actions check before this note, SHA `3ae2c5ba790502364f3a8a934fa7009f553f858e`: API [run 42417009481: PASS](https://github.com/Simplkz/SIM/actions/runs/42417009481), **212/212**; Web [run 42417009389: PASS](https://github.com/Simplkz/SIM/actions/runs/42417009389), TypeScript, Playwright **4/4**, production build. Subsequent documentation-only commit requires its own final-head CI verification.

## M2 — изоляция истории диагностики через API (synthetic-only)

Добавлен API contract-тест со shared fixture, одинаковыми source identities и совпадающими локальными run ID. Tenant A: full→delta success; tenant B: delta-before-full failure→full success. Проверяются границы сессии/tenant, отдельные summary и run histories, last-success, tenant-теги записей, совпадение пяти исходных identities и наличие дополнительной delta-ревизии только у A. Существующий API использует tenant из проверенного session context и отдельный registry engine на tenant; поведение не менялось, дефект не подтверждён.

Код и тесты проверены на SHA `e4cf08bb824f62f8053fbabc880aa7726f7b9f5e`: API Actions [run 42417783448: PASS](https://github.com/Simplkz/SIM/actions/runs/42417783448), **213/213 Python-тестов**, lock/export и loopback Compose/PostgreSQL с миграционным циклом. Изменение API/test/docs-only; Web workflow не запускался для этого head. Проверка покрывает только синтетическую in-memory границу API и не подтверждает БД/RLS или реальную 1С. CP-007 остаётся read-only; Full G0 — **NOT PASSED**.

## M2 — отказ при несовпадении session и tenant (synthetic-only)

Добавлен негативный API-сценарий для dashboard и sync в обоих направлениях: сессия tenant A с заголовком tenant B и сессия B с заголовком A. Ожидается content-safe `404 tenant_not_available` до чтения/изменения engine. До и после попыток сравниваются полные dashboards двух tenant: записи, checkpoint, last-success и diagnostics. В фикстуре повторяются source IDs и engine-local run IDs, а исходные состояния tenant намеренно различаются.

Код/тест SHA `24ebe9c3c3a7e3f30d87c8d4bef74fe35b455c42`: API Actions [run 42454647170: PASS](https://github.com/Simplkz/SIM/actions/runs/42454647170), **214/214 Python-тестов**, lock/export, loopback Compose/PostgreSQL и Alembic cycle. Реализация не менялась; подтверждённого дефекта нет. Проверка относится к synthetic FastAPI/session boundary и in-memory registry, не доказывает DB/RLS или production isolation. CP-007 остаётся read-only; Full G0 — **NOT PASSED**.

## M2 — invalid-session API denial without state access (synthetic-only)

The failure contract is documented before the test changes in [the M2 mixed-sync contract](docs/domain/M2-MIXED-SYNC-CONCURRENCY-CONTRACT.md). The dashboard and sync routes are checked with a missing cookie and an unknown token (expected `401 authentication_required`) and with a known session that has no membership in the requested tenant in both directions (expected `404 tenant_not_available`). Both routes are exercised with valid synthetic sync commands.

The test seeds distinct histories for two tenant engines, captures complete dashboard snapshots and engine identities, and instruments `registry.engine_for`. All invalid requests must stop before registry/engine access; afterwards registry membership, engine identities, records, checkpoints, last-success values, and diagnostics must match exactly. Review found no implementation defect, so runtime code is unchanged.

Code/test SHA `4aa69e8b7f2bc19446beb95ea8483673bfdbde37`: API [run 42456058399: PASS](https://github.com/Simplkz/SIM/actions/runs/42456058399), **215/215 Python tests**, dependency lock/export checks, loopback-only Compose/PostgreSQL and Alembic upgrade/downgrade/re-upgrade. The documented head `f94c5ae50fc7ea63c6c6983ac502e061c542baab` also passed API [run 42456293384](https://github.com/Simplkz/SIM/actions/runs/42456293384) (**215/215**) and Web [run 42456293378](https://github.com/Simplkz/SIM/actions/runs/42456293378) (TypeScript, Playwright **4/4**, production build). This follow-up records those results; final-head Actions are rerun and linked from draft PR #38.

This is synthetic FastAPI/session-boundary and in-memory-registry coverage only; it does not establish DB/RLS isolation, production authentication, or real 1C security. CP-007 remains read-only, Full G0 remains **NOT PASSED**, and no real 1C, credentials, real data, schema, roles, permissions, main, merge, Preview, staging or production changes are included.

## M2 — synthetic route and session-store gates

The contract is recorded in [the M2 concurrency and route-gating document](docs/domain/M2-MIXED-SYNC-CONCURRENCY-CONTRACT.md) before the tests. Both dashboard and sync are exercised across the supported environment boundary: disabled flag in development/test/staging/production gives 404 and no registry; directly constructed staging/production settings with the flag on still give 404 and no registry; enabled development/test with no `SessionStore` gives 503 `authentication_not_configured`, with zero engine lookups and an empty engine map. Validated environment settings reject enabling the flag in both staging and production.

Code/test SHA `a82488864e9065757916c6e556606a3a5d592b12`: API [run 42457047026: PASS](https://github.com/Simplkz/SIM/actions/runs/42457047026), **216/216 Python tests**, lock/export checks, loopback-only Compose/PostgreSQL and Alembic upgrade/downgrade/re-upgrade. Web workflow was not triggered for this API/config/test-only SHA. Final documentation-head Actions are checked separately and recorded in draft PR #39.

No runtime behavior was changed and no implementation defect was confirmed. Tests cover local configuration and synthetic in-memory API assembly, not deployment or production authentication. CP-007 remains read-only, Full G0 remains **NOT PASSED**, and no 1C, real data, credentials, schema, roles, permissions, main, merge or deployment changes are included.

## M2 — SessionStore outage containment (synthetic-only)

The M2 contract now records the current fail-closed behavior before the test: the existing psycopg `OperationalError` is not remapped and currently yields generic HTTP 500 `Internal Server Error` under FastAPI; exception details must not be returned. A synthetic in-memory SessionStore fake raises before it yields tenant context. Both dashboard and sync are exercised with valid requests. The test verifies that neither calls `registry.engine_for` and that the engine map remains empty. No database connection is attempted.

Code/test SHA `642640625d2638b4c336758bcdfda3c9dad5080f`: API [run 42458688053: PASS](https://github.com/Simplkz/SIM/actions/runs/42458688053), **217/217 Python tests**, lock/export checks, loopback-only Compose/PostgreSQL and Alembic upgrade/downgrade/re-upgrade. Web workflow was not triggered for this API/test/contract-only SHA. On documentation SHA `daaec05039a16944e7d4be56058667c7c30e2b45`, API [run 42458851926: PASS](https://github.com/Simplkz/SIM/actions/runs/42458851926) (**217/217**) and Web [run 42458851917: PASS](https://github.com/Simplkz/SIM/actions/runs/42458851917) (TypeScript, Playwright **4/4**, production build). A follow-up note-only commit records these results; final-head Actions are linked from draft PR #40.

No runtime change or new error mapping was introduced. This synthetic contract does not define production outage policy, retries, restore behavior or real SessionStore availability. CP-007 remains read-only; Full G0 remains **NOT PASSED**. No real 1C, credentials, real data, schema, roles, permissions, main, merge or deployment changes are included.


## M2 session transaction-exit failure guard (2026-11-08)

Draft [PR #41](https://github.com/Simplkz/SIM/pull/41) is stacked on #40 and tests a synthetic failure after `SessionStore.tenant_transaction` yields a verified context but while the context exits. The contract was recorded before implementation. The first API run [42459846557](https://github.com/Simplkz/SIM/actions/runs/42459846557) ran **218 tests** and failed only the new regression check: dashboard and sync reached the in-memory engine before the context-exit `psycopg.OperationalError`; sync state was mutated although FastAPI returned generic HTTP 500.

The fix completes the session transaction before either route accesses `registry.engine_for`. At source SHA `98a22efdd6179aebff049c28c499c7a27392a62e`, API Actions [run 42459992649](https://github.com/Simplkz/SIM/actions/runs/42459992649) passed **218/218 tests** in 21.030 s, including locked dependency verification, loopback-only Compose/database migration checks and the synthetic API/core suite. The regression now verifies generic 500/no detail, no engine access, and empty engine state for both routes.

Only the existing `psycopg.OperationalError` and current FastAPI generic 500 behavior are used. No schema, roles, permissions, CP-007 behavior, external 1C, real data or deployment changed. PR #26–#41 remain open draft; Full G0 remains **NOT PASSED**. At the docs-updated commit `af923b03dbf6fb447ad0ccac642c9dfc79f5c87f`, API Actions [42460325140: PASS](https://github.com/Simplkz/SIM/actions/runs/42460325140) and Web Actions [42460325004: PASS](https://github.com/Simplkz/SIM/actions/runs/42460325004). Web completed TypeScript, Playwright browser acceptance and production build; API completed lock/export, loopback Compose/migration checks and the 218-test suite.


## M2 SessionStore failure-phase verification (2026-11-08)

Draft [PR #42](https://github.com/Simplkz/SIM/pull/42) is stacked on #41. The contract was written before tests. The existing synthetic tests cover failures during `tenant_transaction` entry (`SessionNotFound` → 401, `TenantNotFound` → 404, `psycopg.OperationalError` → generic 500) and exit (`psycopg.OperationalError` → generic 500). The new test injects the same existing operational error after context yield, when the route reads `context.tenant_id`.

At test SHA `cc5d2800cc3007137e2fc6830e3924613e597c96`, API Actions [42461106394: PASS](https://github.com/Simplkz/SIM/actions/runs/42461106394) completed **219/219 tests** in 27.185 s, including lock/export and loopback Compose/migration checks. The body failure produces generic HTTP 500 without exception text; both dashboard and valid full-sync avoid `registry.engine_for`, and the registry remains without engines. No runtime changes were required.

Synthetic/in-memory only. No real 1C, customer data, CP-007 write access, schema, roles, permissions or deployment. PR #26–#42 remain open draft and unmerged; Full G0 remains **NOT PASSED**.

## M2 post-session engine failure atomicity (2026-11-08)

Draft [PR #43](https://github.com/Simplkz/SIM/pull/43), stacked on #42, records the expected behavior before tests and adds API-level synthetic checks for engine acquisition, dashboard reads, and sync failures before the first accepted page and after page staging. Existing IntegrationError/SimulatorTransientError handling returns generic HTTP 500 for uncaught acquisition/read failures and a content-safe failed sync summary for handled retries, retaining diagnostics without committing partial records/checkpoints. API code/test SHA `0fbc03c5d95aa172f8a827985bb3bc0edca7d53e`: [run 42462407236: PASS](https://github.com/Simplkz/SIM/actions/runs/42462407236), **222/222 tests** in 37.368 s; same-SHA push run [42462403836: PASS](https://github.com/Simplkz/SIM/actions/runs/42462403836). No runtime defect was found and no runtime code changed. Web was not triggered for the API/test/contract-only commit; final documentation-head Actions are reported in PR #43.

No real 1C/data, CP-007 write access, roles, schema, permissions, main, merge or deployment. PR #26–#43 remain open draft; Full G0 remains **NOT PASSED**.

## M2 post-commit response loss and retry contract (2026-11-08)

Draft [PR #44](https://github.com/Simplkz/SIM/pull/44) defines caller uncertainty when sync commits but its HTTP body is not delivered. The API has no request idempotency key, so a retry is a new operation with a new diagnostic; exactly-once request semantics are not claimed. Synthetic ASGI tests verify full retry of the same snapshot preserves six records and cursor 002, while delta retry starts at committed cursor 002, adds no record from the fixture's empty terminal page, and appends its own success diagnostic.

API code/test SHA `46540c161797520210b4e26f595e2677b8fe4c90`: [run 42463671441: PASS](https://github.com/Simplkz/SIM/actions/runs/42463671441), **224/224 tests** in 26.038 s; push run [42463666661: PASS](https://github.com/Simplkz/SIM/actions/runs/42463666661). No runtime defect found; no runtime code changed. Web was not triggered for the API/test/contract-only commit; final documentation-head Actions are recorded in draft PR #44.

Synthetic only; no 1C, real data, persistence or idempotency-key API. CP-007 remains read-only; PR #26–#44 remain open draft. Full G0 remains **NOT PASSED**.

## M2 sync request idempotency — owner decision and remaining contract proposals (2026-11-08)

Владелец подтвердил: ключ требуется до клиентских автоматических повторов, если они должны вернуть исходный результат; scope — проверенный tenant + доверенный source instance + family операции + key; baseline хранения — scope, digest ключа, fingerprint, статус, ссылка/ID результата и timestamps, без исходного payload. Точный retention отложен до CP-002/CP-003.

Предложены для отдельного согласования: одинаковый ключ с изменённым fingerprint → content-free conflict без обращения к engine; параллельный одинаковый запрос → одно исполнение и ожидание/присоединение, с ограниченным in-progress ответом; завершённый повтор → прежний статус/result reference без нового запуска или диагностики. Коды и ответы не существуют в текущем API.

Ни API, schema, persistence, ни runtime не менялись. TTL, конфликтный response mapping, ожидание конкурентного запроса, replay representation, атомарность и recovery остаются открытыми. CP-007 read-only; Full G0 **NOT PASSED**.


## M2 — синтетическая синхронизация через Web rewrite (2026-11-08)

Добавлен отдельный Playwright сценарий: браузер проходит через Next.js same-origin `/v1` rewrite к loopback FastAPI и выполняет синтетический `POST full sync`. Проверяются успешный ответ и `no-store`, сохранение набора записей и checkpoint, новая запись запуска в диагностике, отказ `404` для чужого tenant до эффекта, неизменность состояния своего tenant и пустое состояние второго tenant. Cookies очищаются в `finally`; используется только test-only in-memory harness из draft PR #49.

На implementation head `752ac14b462b1c226373e5a1ed40b4f5ca46d347` GitHub Actions Web [run 42488057235](https://github.com/Simplkz/SIM/actions/runs/42488057235) прошёл: TypeScript, **6 Playwright tests** (15.3 s) и production build. Первый run [42487761907](https://github.com/Simplkz/SIM/actions/runs/42487761907) упал только на точном сравнении значения заголовка: браузер объединил два одинаковых `no-store` в `no-store, no-store`. Проверка изменена на наличие директивы после разделения; API/runtime код не менялся. Этот результат не подтверждает OIDC, hosted API, БД/RLS, реальную 1С или production readiness. PR #50 остаётся draft поверх PR #49; Full G0 — **NOT PASSED**.


## CP-009 — точное состояние при отсутствующем API-маршруте (2026-11-08)

В Vercel Preview PR #50 браузер показал недоступную сессию, отключённый выбор организации и страницу Next.js 404 для `/v1/auth/session`. UI теперь отдельно сообщает, что маршрут SIM API недоступен в этом окружении; при этом организации и рабочие записи не отображаются. Добавлен Playwright regression test с синтетическим HTML 404. Это не исправляет Preview backend и не подтверждает реальную авторизацию/API.

Кодовый SHA `285d60e2a0bc8ceb64189d209c95191e5dd124f1`: Web Actions [run 42489721668](https://github.com/Simplkz/SIM/actions/runs/42489721668) — PASS: TypeScript, 7 Playwright tests (18.8 s), production build. Изменены только web UI и тесты; API/runtime, OIDC, 1С, БД/RLS, CP-007, schema, roles и permissions не менялись. PR #51 остаётся draft поверх PR #50; Full G0 — **NOT PASSED**.


### Final review on missing API route state — 2026-11-08

A follow-up browser check of the first PR #51 Preview showed the main banner correctly described the missing API route, but the workspace label/status chip still said that no authorized session existed. Both labels now use the API connection state for unavailable/not-configured/missing-route responses; the “session not found” label remains specific to the 401 case. The Playwright regression asserts the unavailable message, disabled organization selector, no fabricated records, and absence of the misleading 401 label.

Two intermediate Web runs exposed test/UX issues and were followed by fixes: [42490359242](https://github.com/Simplkz/SIM/actions/runs/42490359242) had an ambiguous selector after the same title appeared in header and banner; [42490579840](https://github.com/Simplkz/SIM/actions/runs/42490579840) confirmed the remaining stale status-chip label. Final code SHA `f47a5475a76c051874f7771974095c54e7c2b2e4` passed Web [run 42490818678](https://github.com/Simplkz/SIM/actions/runs/42490818678): TypeScript, 7 Playwright tests (16.2 s), and production build. No API/backend or authorization behavior changed. PR #51 remains draft; Full G0 remains **NOT PASSED**.



## CP-009 — повторная проверка серверной сессии (2026-11-08)

Добавлена доступная с клавиатуры кнопка проверки подключения для состояний недоступного, ненастроенного или отсутствующего session API route. Она повторяет только same-origin `GET /v1/auth/session`, очищает выбранную организацию и клиентские данные каталога/поставщиков до запроса и блокирует повторное действие, пока запрос выполняется. Рабочие данные и выбор организации остаются закрыты до успешного ответа сервера. Добавлены RU/KZ подписи.

На code/test SHA `e25b23e46f72af83281315836f1200b93113bb2d` Web Actions [run 42492600596](https://github.com/Simplkz/SIM/actions/runs/42492600596) прошёл: TypeScript, **8/8 Playwright tests** (22.0 s) и production build. Synthetic tests покрывают восстановление после сетевого сбоя, очистку видимых данных при недоступной сессии, клавиатурную активацию и один запрос во время повторной проверки.

Изменены только web UI/CSS и синтетические браузерные проверки. Не менялись API, OIDC, CP-007, схема, роли, permissions, 1С и удалённые окружения. PR #52 открыт в draft поверх PR #51; PR #49–#51 остаются открытыми draft. Full G0 — **NOT PASSED**.


## CP-009 — retry button accessibility and branch-safe CI (2026-11-08)

Focused review of draft PR #52 found no session/authentication bypass: retry calls only the existing same-origin `GET /v1/auth/session`, and the organization remains unselected until a valid server response. The review follow-up moves the interactive retry button outside the live `role=status` region, preserving a separate announcement for session state.

Added six synthetic Playwright cases for 404, 503, and network failure at desktop (1280px) and mobile (390px) widths in a light browser color scheme. They check button naming and visibility, tab/Enter keyboard use, focus-ring and text contrast, target bounds, horizontal overflow, recovery, exactly two GETs to the session endpoint, and no automatic tenant or business-data display.

To prevent this feature branch from creating Vercel deployments while keeping GitHub Actions active, `apps/web/vercel.json` sets `git.deploymentEnabled` to false only for `codex/sim-cp009-retry-a11y-20261108`. Vercel documents this branch-specific setting as disabling deployments for commits on that branch; the project’s known root directory is `apps/web`. Unspecified branches retain the default enabled behavior. The code SHA emitted the GitHub Web workflow on push and no Vercel check/status or new deployment bot comment was observed through GitHub. The Vercel deployment inventory itself was not available through the GitHub connector.

Implementation SHA `77b6fb651b4b987e9960e773d3de2c8c8d347bab`: Web Actions [run 42494579641 — PASS](https://github.com/Simplkz/SIM/actions/runs/42494579641), TypeScript, **14/14 Playwright tests** (35.4 s), production build. This was a CI build, not a deployment.

No OIDC, 1C, real data, API, CP-007, schema, roles or permissions changed. [PR #53](https://github.com/Simplkz/SIM/pull/53) is open and ready for review, stacked on PR #52; PR #49–#52 remain open/draft. No merge or deployment occurred. Full G0 remains **NOT PASSED**.


## CP-009 — bilingual keyboard skip link (2026-11-08)

The workspace skip link now uses the existing RU/KZ locale dictionary: “Перейти к основному содержимому” in Russian and “Негізгі мазмұнға өту” in Kazakh. A synthetic Playwright test checks each accessible name, keyboard Tab focus, Enter navigation to `#main-content`, and language switching. The test uses only a synthetic 401 session and exposes no tenant data.

The feature branch `codex/sim-cp009-localized-skip-link-20261108` is disabled for Vercel automatic deployments by its exact-branch `git.deploymentEnabled: false` entry in `apps/web/vercel.json`; GitHub Actions remain enabled. GitHub showed only Actions checks and no Vercel check/status for this head. The GitHub connector could not read the Vercel deployment inventory, so no claim is made about that external inventory.

Code SHA `f67b7abff06a93e180ccf1eecf8ee3f76eee975c`: push Web run [42499151401 — PASS](https://github.com/Simplkz/SIM/actions/runs/42499151401) and PR Web run [42499491490 — PASS](https://github.com/Simplkz/SIM/actions/runs/42499491490), both on this SHA: TypeScript, **15/15 Playwright tests** (35.2 s push; 35.9 s PR), production build.

[Draft PR #54](https://github.com/Simplkz/SIM/pull/54) is stacked on [PR #53](https://github.com/Simplkz/SIM/pull/53), which remains open and ready for review; PR #49–#52 remain open/draft. No merge or deployment was requested. Full G0 remains **NOT PASSED**.


## CP-009 — RU/KZ switcher and responsive navigation keyboard access (2026-11-08)

Added synthetic Playwright checks for the RU/KZ language switcher and workspace navigation at phone (390px), tablet (768px), and desktop (1280px) widths. The checks exercise Tab focus, Enter and Space activation, visible keyboard focus, the mobile/tablet navigation toggle, section selection, and horizontal overflow. An Escape-close case exposed a confirmed issue: after the mobile navigation closed, focus became inactive instead of returning to its toggle on phone and tablet.

Fixed the Escape behavior to restore focus to the mobile navigation toggle only when the open mobile/tablet menu is dismissed. No desktop behavior or server/API contract changed.

The feature branch `codex/sim-cp009-keyboard-nav-a11y-20261108` has an exact-branch `git.deploymentEnabled: false` rule in `apps/web/vercel.json`; GitHub Actions stay enabled. GitHub showed Actions checks and no Vercel check/status. The deployment inventory itself is unavailable through the GitHub connector.

Before the fix, [run 42500594238](https://github.com/Simplkz/SIM/actions/runs/42500594238) reported **21 passed, 2 failed**: focus restoration on phone and tablet. Fixed implementation SHA `14c89dce9431e72153d2db47477a8d82ea150e91`: push Web run [42500896159 — PASS](https://github.com/Simplkz/SIM/actions/runs/42500896159), TypeScript, **23/23 Playwright tests** (33.7 s), production build; PR Web run [42501098345 — PASS](https://github.com/Simplkz/SIM/actions/runs/42501098345), TypeScript, **23/23 Playwright tests** (48.4 s), production build.

[Draft PR #55](https://github.com/Simplkz/SIM/pull/55) is stacked on [draft PR #54](https://github.com/Simplkz/SIM/pull/54). PR #53 remains open/ready for review; PR #49–#52 remain open/draft. No merges, Preview, staging, or production deployments. No OIDC, 1C, real data, API, CP-007, schema, roles, or permissions changes. Full G0 remains **NOT PASSED**.


## CP-009 — mobile navigation focus handoff (2026-11-08)

A synthetic keyboard scenario confirmed that selecting a workspace section closed the phone/tablet navigation but left focus inactive on the now-hidden menu item. Navigation from the mobile/tablet sidebar now moves focus to the selected section's `h1` after the section is rendered. The focused heading is programmatically focusable and has a visible keyboard-focus indicator. Desktop navigation behavior is unchanged.

Playwright checks cover phone (390px) and tablet (768px) selection after keyboard activation, including heading focus and visible focus style. Initial test-first run [42502002679](https://github.com/Simplkz/SIM/actions/runs/42502002679) reported **23 passed, 2 failed** due to inactive focus. Fixed implementation SHA `a03ef3aa43f16b0db08a7802355a7b5c03da7b0d`: push run [42502361001 — PASS](https://github.com/Simplkz/SIM/actions/runs/42502361001) and PR run [42502588804 — PASS](https://github.com/Simplkz/SIM/actions/runs/42502588804), each with TypeScript, **25/25 Playwright tests**, and production build.

The exact branch `codex/sim-cp009-nav-focus-20261108` retains `git.deploymentEnabled: false` in `apps/web/vercel.json`. GitHub showed Actions checks and no Vercel check/status; the deployment inventory is unavailable through the GitHub connector.

[Draft PR #56](https://github.com/Simplkz/SIM/pull/56) is stacked on [draft PR #55](https://github.com/Simplkz/SIM/pull/55). PR #49–#55 remain open and unmerged; PR #53 is ready for review. No Preview, staging, or production deployment; no OIDC, 1C, real data, API, CP-007, schema, roles, or permissions changes. Full G0 remains **NOT PASSED**.

## CP-009 — all-section phone/tablet keyboard focus (2026-11-08)

- Synthetic Playwright coverage checks keyboard selection and re-selection of the active section for Overview, Catalog, and Suppliers on phone (390px) and tablet (768px), including visible focus on the selected section heading.
- The six viewport/section scenarios passed; no additional focus defect was found, so runtime behavior was not changed.
- Code/test SHA `a42dcf1156bd998aa452eecfc4856087c478e52f`: push Web run [42504541016 PASS](https://github.com/Simplkz/SIM/actions/runs/42504541016) and PR Web run [42504808416 PASS](https://github.com/Simplkz/SIM/actions/runs/42504808416); both passed TypeScript, **29/29 Playwright tests**, and production build.
- Branch `codex/sim-cp009-nav-all-sections-20261108` has `git.deploymentEnabled: false` in `apps/web/vercel.json`; GitHub Actions passed with that exclusion in effect. No Preview was started.
- Draft [PR #57](https://github.com/Simplkz/SIM/pull/57) is stacked on draft PR #56. No merge, API, CP-007, schema, roles, permissions, OIDC, 1C, or real-data changes. Full G0 remains **NOT PASSED**.

## ZITADEL browser logout CSRF hardening

A focused review found that the browser OIDC logout route revoked the SIM session without checking request origin. The route now rejects missing or foreign origins before touching the session store; it compares the request origin with the configured callback URI origin and permits a same-origin Referer fallback only when Origin is absent. Synthetic ASGI regression tests cover same-origin success, foreign/missing-origin refusal without revocation, and the Referer fallback. GitHub Actions must still execute these checks; no hosted ZITADEL flow has run.

## CP-009 clean runner/build follow-up (2026-12-04)

The ordinary Playwright `webServer` teardown stalled after `Terminating the WebServer`. To verify the suite without changing tracked configuration, synthetic FastAPI and Next.js were started as separate local processes; a temporary config imported `playwright.config.ts` and changed only both `reuseExistingServer` values to `true`. The full suite exited normally: **39 passed (1.0 min), exit code 0**, including all three loopback tests. The temporary config and logs were removed; both owned processes were stopped and ports `4173/4174` were free. `npm.cmd run typecheck` passed (exit 0). With Next stopped, standard `npm.cmd run build` passed on Next.js 15.5.28 (exit 0; static pages 5/5, build traces completed). `EPERM` did not reproduce, so the original trigger remains unknown and is not claimed fixed. No `.env`, auth change, commit, push, or deployment occurred.

## CP-009 locale announcement follow-up (2026-12-04)

The entry-screen RU/KK switch now announces the selected language through a polite screen-reader status region; only presentation/accessibility changed. Synthetic full Playwright with the loopback API enabled passed **39/39, exit code 0 (1.2 min)**, including responsive entry/workspace checks and all three synthetic FastAPI loopback scenarios. The runner reused separately started local servers through a temporary config; the config was removed and ports `4173/4174` were later confirmed free. `npm.cmd run typecheck` passed (exit 0). Standard production build **failed**, exit code 1, on Next.js 15.5.28: `EPERM: operation not permitted, mkdir 'apps/web/.next/types/app/workspace'`. The existing parent is a normal directory and its ACL grants the current user Full Control; the failing target did not exist after failure. The cause remains unknown; no `next.config.ts` or `distDir` workaround was applied. Temporary test logs were outside the repository; sandbox cleanup could not remove one locked stderr log, but no listener remained on the test ports. No auth, API, business logic, `.env`, OIDC, 1C, commit, push or deployment change. The user's existing diff in `apps/web/tests/cp009-web.spec.ts` was preserved.

## CP-009 EPERM investigation (2026-12-04)

At local HEAD `fcb58d57b96903697886d05e68415e29f499559d`, the exact build failure was `EPERM: operation not permitted, mkdir 'C:\Users\ecogr\Documents\Codex\2026-11-09\SIM\apps\web\.next\types\app\workspace'`. No listener on `4173/4174` or Node/Python/uv process was found before the diagnostic. `.next/types/app` is a normal directory; its DACL grants `LENOVO\ecogr` Full Control. The target did not exist after failure. A direct Node `mkdirSync` and `rmdirSync` probe on that exact target succeeded under the same account, so a permanent ordinary DACL denial is not confirmed. The process token reports low integrity, but the SACL/mandatory label could not be inspected because `SeSecurityPrivilege` is unavailable. Windows Defender preferences failed to load, Defender Operational log access was unauthorized, and `handle.exe`/Process Monitor were not installed. These observations do not identify the intermittent trigger. No source/config change or workaround was made; TypeScript/Playwright/build were not rerun after investigation because no confirmed fix exists. Existing user changes, including `apps/web/tests/cp009-web.spec.ts`, remain intact; no commit, push or deployment.

## CP-009 — повторная проверка Windows build и полного loopback (2026-12-04)

Полный Playwright-набор завершился **39/39, 59.2 s, exit 0**, включая три синтетических FastAPI loopback-сценария. Чтобы runner штатно завершился в этой изолированной Windows-среде, API и Next.js были запущены отдельно на 127.0.0.1:4174 и :4173, а для теста использовался временный config без управляемого Playwright webServer. Временный config удалён, оба созданных сервера остановлены, порты свободны. npm.cmd run typecheck — **PASS, exit 0**.

Стандартный npm.cmd run build на Next.js 15.5.28 остаётся непостоянным: один обычный запуск завершился EPERM при mkdir в .next/server/app/workspace; диагностический повтор и последующий обычный повтор завершились **exit 0**. В успешном трассированном запуске временный Node hook зафиксировал два EEXIST callback-вызова из Next/Webpack mkdirp во время emitFiles на том же пути. Прямой mkdir существующей папки возвращает EEXIST; создание/удаление тестового файла и папки проходит; ACL предоставляет LENOVO\ecogr Full Control. Это подтверждает место операции и параллельные/повторные попытки создать каталог, но не доказывает, что именно они вызвали EPERM. **Первопричина EPERM не установлена, исправление кода не подтверждено.** next.config.ts не менялся, distDir workaround не применялся; все пользовательские diff, включая apps/web/tests/cp009-web.spec.ts, сохранены. .env, OIDC, 1С, commit, push и deployment не использовались. Full G0 остаётся **NOT PASSED**, M2 Runtime — **BLOCKED**.

## CP-009 — direct Windows mkdir callsite trace (2026-12-04)

A temporary Node fs hook reproduced the standard Next.js 15.5.28 failure and captured the failing call: fs.mkdir(callback), errno -4048 / EPERM, syscall mkdir, target .next/types/app/workspace absent immediately before the call. The caller stack is Next's bundled Webpack mkdirp → emitFiles → WriteFileJob.ondone. The same build recorded a successful mkdir followed by EEXIST for .next/server/app/workspace. The exact Win32 reason for the EPERM remains unconfirmed.

Sync, callback and promises-based Node mkdir/rmdir create-remove probes at the exact types target passed 15/15 times after the failed build; the user ACL is Full Control and the path is not a reparse point. Built-in WPR FileIO tracing could not start under this token (0x80070005 Access is denied), so no kernel file-operation trace was obtained. No source or Next configuration fix is justified by these results; TypeScript, full Playwright and build were not rerun because the cause is not yet fixed. No .env, OIDC/1C, commit, push or deployment. Full G0 remains NOT PASSED; M2 Runtime remains BLOCKED.

## CP-009 — RU/KK cross-tab preference check (2026-12-06)

Added a synthetic browser case for the entry screen and workspace in two same-origin tabs. It checks RU→KK and KK→RU propagation, resetting to RU when `sim.locale` is removed in the other tab, and continued keyboard use after that tab closes. The focused case passed **1/1 (11.7 s, exit 0)**; the complete `cp009-entry-locale.spec.ts` file passed **9/9 (16.2 s, exit 0)** on Chromium. The tests used synthetic responses only.

`git diff --check` and `npm.cmd run typecheck` passed (exit 0). Standard production build on Next.js 15.5.28 failed (exit 1): `EPERM: operation not permitted, mkdir 'C:\Users\ecogr\Documents\Codex\2026-11-09\SIM\apps\web\.next\server\app\workspace'`. The exact system cause remains unknown; no source/build configuration workaround was applied. The managed Playwright `webServer` attempt did not return a final summary and was interrupted; successful results above came from an externally started local Next.js server and a temporary Playwright config without `webServer`, which was removed afterward. The server was stopped and checked ports were free before build.

The pre-existing user diff in `apps/web/tests/cp009-web.spec.ts` remains untouched (`12` insertions, `2` deletions). No `.env`, secret, hosted ZITADEL, 1C, commit, push, or deployment was used. Full G0 remains **NOT PASSED**; M2 Runtime remains **BLOCKED**.

## CP-009 — полный локальный повтор (2026-12-06)

После разрешения локального loopback для этой тестовой сессии синтетические FastAPI и Next.js отвечали на `127.0.0.1:4174` и `:4173`. Полный Playwright завершился штатно: **40/40 passed (1.0 min), exit 0**, включая три синтетических loopback сценария и тест межвкладочной синхронизации RU/KK. Для устранения зависания teardown Playwright использовал временную копию конфигурации с `reuseExistingServer: true` и заранее поднятые серверы. Временная конфигурация удалена; оба принадлежащих тесту сервера остановлены. Наблюдаемая проблема штатного harness — отсутствие итоговой сводки при управляемом им lifecycle `webServer`; точный источник ожидания/зависания внутри Windows process tree не установлен.

`git diff --check` — **PASS, exit 0**; `npm.cmd run typecheck` — **PASS, exit 0**. Обычный `npm.cmd run build`, запущенный после остановки Next.js и проверки свободных портов, завершился **PASS, exit 0** на Next.js 15.5.28; static pages **5/5**. На этот раз `EPERM` не воспроизвёлся. Перед сборкой `.next/server/app/workspace` был обычным каталогом с ACL Full Control для текущего пользователя; Node и listeners отсутствовали. Точный системный источник прежнего intermittent `EPERM` остаётся **неизвестным**: текущий процесс не администратор, WPR не записывал трассу; код и `next.config.ts` не изменялись, workaround для `distDir` не применялся.

Пользовательский diff `apps/web/tests/cp009-web.spec.ts` сохранён (12 добавлений, 2 удаления). Никаких `.env`, секретов, OIDC, 1С, commit, push или deployment не было. Full G0 остаётся **NOT PASSED**, M2 Runtime — **BLOCKED**.

## CP-009 — повтор TypeScript, Playwright и build (2026-12-06)

На ветке `codex/sim-cp009-entry-bilingual-20261110`, HEAD `fcb58d57b96903697886d05e68415e29f499559d`, `git diff --check` и `npm.cmd run typecheck` завершились с **exit 0**. Полный синтетический Playwright-набор завершился штатно: **40/40 passed (1.1 min), exit 0**, включая три loopback-сценария; временная конфигурация и созданные тестовые серверы удалены/остановлены.

При остановленном Next.js стандартный `npm.cmd run build` завершился **exit 1** на Next.js 15.5.28: `EPERM: operation not permitted, mkdir 'C:\Users\ecogr\Documents\Codex\2026-11-09\SIM\apps\web\.next\types\app\workspace'`. После ошибки целевой объект отсутствует, родитель — обычный каталог; ACL предоставляет `LENOVO\ecogr` Full Control. На момент проверки Node/Python процессов и listeners на 4173/4174 не было.

Доступная привилегированная FileIO ETL-трасса записана 2026-12-04, а не во время этого сбойного build; потерь событий не указано. В ней `node.exe` успешно создал `.next\server\app\workspace` (`STATUS_SUCCESS`). События `STATUS_ACCESS_DENIED` относятся к открытию `C:\Program Files\nodejs\node.exe`, поэтому они не подтверждают отказ на `.next`. Текущий WPR не записывает трассу. **Причина `EPERM` не установлена**; код и `next.config.ts` не менялись, обходной `distDir` не применялся. Пользовательский diff `apps/web/tests/cp009-web.spec.ts` сохранён: 12 добавлений, 2 удаления. `.env`, секреты, ZITADEL, 1С, commit, push и deployment не использовались.

7 декабря проверка подтвердила, что текущий процесс не elevated (`IsAdministrator=False`). Повторный `wpr -start FileIO -filemode` завершился `0x80070005 Access is denied`; `wpr -status` подтвердил, что запись не началась, новый ETL не создан. Поэтому трассу именно сбойного запуска получить не удалось; TypeScript/Playwright/build после установления причины не повторялись, поскольку причина не установлена и исправление не вносилось.
