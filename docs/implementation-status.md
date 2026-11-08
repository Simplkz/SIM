# SIM — статус реализации

> **Текущая марка (решение владельца, 2026-11-07): SIM — Smart Integrated Management.** `SIMA` сохранено только в исторических baseline/этапах, именах веток и совместимом API-заголовке. M0 не выявил подтверждённых кандидатов на удаление legacy-файлов; CostPilot материалы оставлены как источник для проверки переноса и формул. Full G0: **NOT PASSED**.

## M1-2 — clean ERP contract core (implemented; GitHub CI passed)

Feature branch `codex/sima-3.0-m1-2-erp-contract-core-20261107` starts at approved M1 head `f04dff6134cff1b98f4285bb0632228b621358f8`. The tested source head was `86abedbc03c5f4e069d4b231fd985c1eaf1f732a` in draft PR [#16](https://github.com/Simplkz/SIM/pull/16).

`apps/api/src/sima/erp_contracts.py` implements pure normalization/validation for product, warehouse, inventory balance, sale line and return line using the existing Python standard library. The versioned synthetic fixture provides explicit unit/status mappings; the M1 test module calls runtime normalizers rather than a parallel oracle.

Coverage includes trusted tenant/source context, prohibited payload scope fields, explicit legal-entity/product/warehouse/sale references, same-entity checks, opaque revisions/idempotency without ordering/current-version selection, freshness unknown, exact Decimal strings, preserved source identifiers/dates/units, nullable stock measures, status-gated sales, separate returns, missing/foreign links, quality flags and content-free errors.

- API [GitHub Actions run 42295291474: PASS](https://github.com/Simplkz/SIM/actions/runs/42295291474) on PR source head `86abedbc03c5f4e069d4b231fd985c1eaf1f732a`: locked dependency sync/export, loopback-only Compose, ephemeral PostgreSQL migration upgrade/downgrade/re-upgrade, readiness, **151/151 tests total** including **34 M1-2 contract tests**.
- Web [run 42295291385: PASS](https://github.com/Simplkz/SIM/actions/runs/42295291385) on the same PR source head: TypeScript, Playwright **4/4**, Next.js production build.
- Pre-fix API [run 42294973733: FAIL](https://github.com/Simplkz/SIM/actions/runs/42294973733): one test asserted unequal idempotency values for two records without source revisions (both correctly `None`). The test was corrected to provide an explicit revision, then the final API workflow passed.
- Web [run 42294973567: PASS](https://github.com/Simplkz/SIM/actions/runs/42294973567) also completed before the final test-only correction.

The module assumes its caller has already authenticated and constructed a tenant-scoped trusted context; it does not enforce membership/RLS. No database/API/auth/persistence/sync/outbox, adapter, dependency, schema, role/permission, finance field or formula changed. No local execution, real 1C, customer data, hosted service or deployment was used. Full G0 remains **NOT PASSED**.


## M2 — Synthetic Integration Core; runtime adapter blocked

Current feature branch `codex/sim-m2-synthetic-core-20261107` is based on proposal PR #25 head `a3c078bcaf89027c041c1035ebc2a13a8c92059c`. PR #23, #24, #25 and #26 remain open draft. The tested code/test SHA is `5e5a6f40d459d4a1029a35714bb9fc2efc99dd90`.

This branch adds an in-memory synthetic response simulator, mapping/validation engines against the approved M1 normalizers, atomic full/delta synchronization, exact opaque cursor checkpoints, bounded transient retries, version-key idempotency/conflict rejection, non-destructive reconciliation, freshness/quality monitoring, and an opt-in authenticated dashboard/sync API restricted to development/test. Full snapshots require an explicit completeness marker. Absent rows are reported, never deleted. No newest revision is selected; freshness remains unknown.

The simulator fixture marks installed 1C versions, interface and object names Unknown. All sample records are synthetic. The M2 Evidence Checklist is [M2-EVIDENCE-CHECKLIST.md](domain/M2-EVIDENCE-CHECKLIST.md); it separates synthetic test results from verified environment evidence, unknowns and blocked runtime work.

**M2 runtime adapter remains NOT STARTED.** Exact installed platform/configuration builds, isolated synthetic bases, version-specific REST/OData objects and methods, read-only grants/negative write tests, CP-002 review and CP-003 infrastructure/DR evidence are still open. No real 1C, credentials, files, client records, hosted service or persistent sync state was added. No database schema, migration, role, permission, finance formula or business calculation was changed. Full G0 remains **NOT PASSED**.

GitHub Actions for code/test SHA `5e5a6f40d459d4a1029a35714bb9fc2efc99dd90`: [API run 42396756557: PASS](https://github.com/Simplkz/SIM/actions/runs/42396756557) passed lock/sync/export verification, loopback-only Compose/PostgreSQL, Alembic upgrade/downgrade/re-upgrade and **200/200** Python unit/API/contract tests; [Web run 42396756495: PASS](https://github.com/Simplkz/SIM/actions/runs/42396756495) passed TypeScript, Playwright **4/4**, and the production build. These checks cover only the synthetic GitHub-hosted environment, not a real 1C runtime.

## M1 Contract Foundation — synthetic baseline approved; contract vectors pass

Owner confirmed the recommended synthetic baseline on 2026-11-07. Branch codex/sima-3.0-m1-erp-read-contract-20261107, based on M0 PR #15 head b72c45062748c3c695271205040a8ab087cb3857, contains the logical read-only contract and a test-only synthetic reference oracle plus versioned fixture apps/api/tests/fixtures/erp_read_contract.v1.json. It does not exercise application runtime or connect to 1C. API [run 42291210220: PASS](https://github.com/Simplkz/SIM/actions/runs/42291210220) on test commit `7c0407d0270ea3fe2e70a27de0b11269228628a8`: lock/sync/export, loopback-only Compose, ephemeral PostgreSQL migration upgrade/downgrade/re-upgrade, and 145/145 synthetic tests (28 M1 reference-vector tests). Web [run 42289799401: PASS](https://github.com/Simplkz/SIM/actions/runs/42289799401) on documentation commit `e80896ad27776c214ddd4b8e20d83bf3ee48bb23`: TypeScript, Playwright 4/4, production build. No API, schema, migration, formula, grants or permissions changed. Remaining 1C version/technical owner, exact entity/snapshot mappings, revision ordering, freshness thresholds and CP-002 retention questions remain open. G0 NOT PASSED.


## M0 расширенный inventory update — 2026-11-07

GitHub-only inventory сравнил CostPilot main (d00cb5fd87fa90cdc4a010c74baf7d9acfc598af, 65 tracked files) и legacy branch codex/sima-foundation-20261105 (22174943367aca3104a0e0ede43b4b475792382c, 173 files; 34 ahead, 0 behind; 108 added/27 modified). Текущий M0 PR #15 head до этого дополнения — 8045099d222f13dc251f5a4ec48c1b720ddc27e4, 97-file tree, основан на неслитом PR #14. Подробные runtime/API routes, 21 legacy migrations/tables/RLS, formula semantics, control fixtures, tests, dependency inventory и module dispositions — [M0 audit §10](decisions/SIMA-3.0-M0-AUDIT-2026-11-06.md#10-расширенный-реестр-costpilot--sima-30-github-only-2026-11-07).

Legacy CostPilot CI на exact SHA [42005121843](https://github.com/Simplkz/CostPilot/actions/runs/42005121843) **FAIL**: environment/migrations, TypeScript, unit/import and SQL passed; E2E 8 passed / 11 failed; production build skipped. Один подтверждённый пример — label drift в workspace-switcher test. Не использовать этот branch как полностью passing replacement. SIMA #15 inventory commit [67b8d81d996d590f8a9194ee176b824230f93f94](https://github.com/Simplkz/SIM/commit/67b8d81d996d590f8a9194ee176b824230f93f94) Web [42279833489: PASS](https://github.com/Simplkz/SIM/actions/runs/42279833489): TypeScript, Playwright 4/4, production build. API [42262769562](https://github.com/Simplkz/SIM/actions/runs/42262769562) 117/117 относится к parent #14 SHA 0efa9b..., так как M0 diff документационный. No eligible deletion candidates; local copies/database contents were not inspected; no files/data were deleted. Full G0 remains **NOT PASSED**.

## Актуальный baseline и M0 (2026-11-06)

Владелец принял Master TZ v1.0, исходно названное SIMA 3.0, как целевой baseline; текущее имя продукта — SIM. Решение записано в [ADR 0002](adr/0002-sima-3.0-roadmap-supersession.md); первичный code/migration/test inventory — в [M0 audit](decisions/SIMA-3.0-M0-AUDIT-2026-11-06.md).

Текущая рабочая ветка: `codex/sima-3.0-m0-audit-20261106`, создана от проверенного PR #14 snapshot `0efa9b6a9dd5d086d3f147535bc1a64d4ec256b1`. PR #14 открыт как draft и не слит. На его head GitHub Actions API [42262769562: PASS](https://github.com/Simplkz/SIM/actions/runs/42262769562) — 117/117 synthetic tests, lock/export и migration cycle; Web [42262769615: PASS](https://github.com/Simplkz/SIM/actions/runs/42262769615) — TypeScript, Playwright 4/4 и production build. Для M0 ветки Web [42272874303: PASS](https://github.com/Simplkz/SIM/actions/runs/42272874303) на commit `b4fb1d9453a2e54e26385ac0ed47f3b1ab866ced`: TypeScript, Playwright 4/4 и production build; API workflow не запускался, поскольку diff документационный.

M0 начат, но не завершён: первичная inventory API routes, Alembic revisions/tables, tests и web surface выполнена и записана в M0 audit. Открыты детальная dependency map, план версий/rollback переносимых CostPilot сценариев, полнота roadmap ADR, независимый review и CI M0 ветки. Реального 1С connector, SIM KPI dashboard, Decision Engine, Cash/Scenario Lab, AI gateway и controlled writeback пока нет. В SIM есть лишь синтетические CP-001 control fixtures, не production calculation engine. Full G0 остаётся **NOT PASSED**; клиентские данные, реальные интеграции, пилот и production заблокированы.

Следующие целевые фазы — M0 → M1 → M2 → M3 → M4; M5–M7 идут позднее по Master TZ. Подробная историческая CP-разработка ниже сохраняется как доказательство и источник повторного использования, а не как новый приоритетный roadmap.


**Дата:** 2026-11-06  
**Репозиторий:** [`Simplkz/SIM`](https://github.com/Simplkz/SIM) (private). Имя продукта — Smart Integrated Management.  
**Исторический CP snapshot:** `codex/sima-cp011-web-readonly-20261106` (предыдущая фиксация статуса; актуальный baseline/M0 выше).  
**Источник content snapshot:** `Simplkz/CostPilot` branch `codex/sima-foundation-20261105`, commit `22174943367aca3104a0e0ede43b4b475792382c`.  
**Перенос:** SIM-only документы и минимальный API; полная история CostPilot и legacy-приложение не копируются.

## Предыдущие CP-подтверждения до принятия SIMA 3.0 Master TZ

- Владелец поручил продолжать CP-001–003, записать G0 с открытыми рисками и принять CP-005 technical defaults; запись решения находится в `docs/decisions/G0-CP005-OWNER-RECORD-2026-11-05.md`.
- Limited GO распространяется только на код и contract tests с synthetic fixtures в GitHub feature branch. Полный G0 для клиентских данных, пилота и production не пройден.
- Владелец подтвердил сегмент и границы R1 CP-001, а также направление модульного монолита CP-003 (Next.js/TypeScript, FastAPI/Python, PostgreSQL/Alembic, worker для длительных задач) 2026-11-05.
- Владелец — ответственный за открытые вопросы. Квалифицированные юридический и бухгалтерский/налоговый reviewers не назначены; это не заменяет экспертную проверку.
- Провайдер и hosted-инфраструктура не выбраны; стоимость, SLA, backup/RPO/RTO и ответственный за эксплуатацию не подтверждены.
- Исторически владелец утвердил имя SIMA и создал отдельный private GitHub repository; 2026-11-07 продукт и репозиторий переименованы в SIM.
- Blueprint из `docs/blueprint/` перенесён из CostPilot без удаления оригиналов.
- Работа ведётся в отдельной feature-ветке; `main`, staging и production не изменялись.
- CostPilot остаётся отдельным legacy-источником возможного выборочного повторного использования; схема и данные не переносились.

## Реализовано

- FastAPI-каркас `apps/api`: `GET /health/live`; `GET /health/ready` сообщает TCP-доступность PostgreSQL и не выводит учетные данные.
- Конфигурация `SIMA_ENV`, `SIMA_LOG_LEVEL`, `SIMA_DATABASE_URL` с проверкой допустимых значений и PostgreSQL URL. Неправильные URL преобразуются в безопасную ошибку без вывода значения.
- Server-generated request ID и защитные HTTP-заголовки для API-ответов.
- Unit/ASGI contracts для настроек, ошибок readiness, request ID, заголовков и неизвестного пути.
- Python runtime закреплён на 3.14.10; FastAPI 0.161.1 и Uvicorn 0.54.0 зафиксированы напрямую.
- `uv.lock` содержит транзитивные версии и artifact hashes; `requirements.txt` — сгенерированный hash-pinned export.
- GitHub Actions проверяет закреплённые зависимости, hash-pinned export, loopback-only Compose, PostgreSQL smoke, цикл Alembic upgrade/downgrade/re-upgrade и тесты на синтетических данных.
- План domain contracts для каталога, поставщиков и tenant/legal entity boundaries: `docs/domain/catalog-supplier-contracts.md`. Это проект документации, не схема/код.
- Root `.env.example` не содержит секретов; `.gitignore` закрывает Python-кэши, окружения, локальные базы и env-файлы.

## Проверки и доказательства

- Исторический read-only lock/API run в CostPilot **42004055211: PASS**, оба тогдашних ASGI теста прошли.
- Исторический итоговый run в CostPilot **42004608929: PASS**: `uv lock --check`, `uv sync --locked`, сравнение экспортированного `requirements.txt`, **2/2 теста**.
- В SIMA исторические GitHub Actions [run 42006671690: PASS](https://github.com/Simplkz/SIM/actions/runs/42006671690) и [run 42006932642: PASS](https://github.com/Simplkz/SIM/actions/runs/42006932642) относятся к раннему API snapshot: lock/export-проверки и **2/2 теста** прошли на GitHub-hosted Linux/Python 3.14.10.
- Текущий код после добавления URL edge cases — commit `5cbfc0ecb55c219d3239ea2c33b471a5fc0c85b3`; документационное уточнение — `884a2f275a12460cf9aa17e52938aa91a4f289ab`. Для текущей версии GitHub combined status вернул **0 status checks**; доступный workflow-runs connector показывает только PR-triggered runs. Текущий push run не подтверждён, и локальные тесты не запускались. Не переносить исторический PASS на текущий snapshot.
- Первая историческая read-only попытка **42004413768: FAIL** только на сравнении пути файла в autogenerated заголовке; тесты в этом прогоне не запускались. Ошибка исправлена в последующем pass.
- Эти проверки не подтверждают схему БД, OIDC, tenant isolation, правовую/налоговую корректность или production readiness.

## Не завершено и открытые риски

- CP-001: сегмент/R1, три outcome metrics и high-level source-of-truth mapping подтверждены владельцем. Canonical arithmetic-only KZ-01/EA-01/IM-01 set v1.0.0 and Decimal regression tests are added on this branch; the fixture reconciles earlier conflicting EA/IM examples but still needs qualified finance/tax review. Metric baseline/targets and detailed field-level source/version/override rules remain open. SIX is selected as an ISO 4217 reference source in the review packet; a versioned snapshot and runtime validation are not implemented.
- CP-002 остаётся открытым: текущая data-map — legacy-based draft, нужны runtime data/processor/region/retention inventory и заключения юриста РК и бухгалтера/налогового специалиста. Review checklist и первичные официальные источники: `docs/compliance/CP-002-CP-012-CURRENCY-REVIEW-PACKET.md`. Реальные данные запрещены до sign-off.
- CP-003: направление архитектуры принято; владелец взял техническую ответственность/координацию. Provider quote, размещение, стоимость/SLA и backup/RPO/RTO не подтверждены; backup-контакт ещё не определён.
- Полный G0 для пилота/реальных данных не пройден. Действует ограниченное owner-разрешение на synthetic-only разработку; не подключать реальных клиентов, hosted pilot, staging/production или внешнюю AI-обработку.
- Технические defaults CP-005 приняты для реализации, но юридическая валидация реквизитов и retention остаётся открытой.
- CP-004 завершён по GitHub CI: pinned Dockerfiles/actions, Python 3.14.10, uv 0.13.7, hash-pinned lock/export, loopback-only Compose и PostgreSQL/API smoke подтверждены run 42038002409. Локальный Windows Compose пользователем не запускался; readiness проверяет только TCP.
- CP-005 реализовал начальную tenant/user/legal-entity/membership-схему, отдельные роли migrator/app и synthetic relational/grant tests. CP-006/007 baseline проходит contract tests на проверенной parent-ветке. CP-008 добавил append-only audit/outbox и ограниченные worker-функции; теперь есть one-shot dispatcher/handler contract и синтетическое подключение команды к обработчику. GitHub Actions run 42066982373 passed **47/47 tests**. Постоянный worker process, настоящие domain tables/handlers/API, админский retry и provider login lifecycle остаются незавершёнными.
- Legacy-файлы не удалялись; CostPilot не объединён с SIM.

## Следующий шаг по плану

CP-004–007 имеют успешные GitHub CI-проверки. CP-008 dispatcher/handler contract and synthetic event flow прошли GitHub Actions run 42066982373 (47/47 tests and full migration cycle). Technical G1 recheck passed for the implemented synthetic CP-006–008 scope; the record distinguishes test evidence from full gate/sign-off. CP-009 web scaffold is implemented on the separate CP-009 branch; see the verified run below. Full G0 remains NOT PASSED, so real data and pilot are prohibited.

## Текущее продолжение

CP-004: подтверждён GitHub PR run 42038002409 на CP-004 ветке. Проверены lock/sync/export, 14/14 unit/ASGI tests, Compose PostgreSQL/API и ответ TCP readiness. Локальный Windows запуск не проводился.

CP-005: initial Alembic identity migration, synthetic A/B relational contract tests, and separate least-privilege migration/app roles are implemented on `codex/sima-cp005-base-schema-20261105`. After fixing the migration URL password interpolation, test `PYTHONPATH`, and generated export newline, strict committed-lock GitHub Actions run 42041397536 passed on head `5000fc9208c35fc3753d1932e7bc47bf5e369a8a`: 20/20 tests, lock/export check, Compose PostgreSQL smoke, migration upgrade/downgrade/re-upgrade, and TCP readiness. Earlier failed attempts 42039945573, 42040502386, and 42041044957 are superseded by this passing run.

The CP-005 schema contracts verify composite tenant/legal-entity FK rejection and DB role grants; CP-006/007 later added auth and row-visibility isolation. CP-008 adds persistent audit/outbox primitives. Full G0 is NOT PASSED; no real data or pilot. CI uses ephemeral synthetic data; local Windows Compose was not run.


## CP-006/007/008 — текущая ветка

- Работа выполняется только через GitHub на `codex/sima-cp008-audit-outbox-20261105`, поверх CP-005 и проверенного CP-006/007. `main`, staging и production не менялись.
- CP-006 baseline: RS256/JWKS ID-token verifier с exact issuer/audience и одноразовым nonce; state/nonce cookie challenge; opaque HttpOnly/SameSite session cookie с хешем в БД; server-side logout; tenant list из живых memberships; выбор tenant проверяется под RLS. Удаление membership инвалидирует сессии пользователя. Email/имя не читаются и не сохраняются.
- CP-007 baseline: RLS/FORCE RLS, read-only app grants на identity/legal-entity таблицах; user/tenant context устанавливается после проверки session и membership на одном соединении. Контракты охватывают межтенантную видимость, отсутствие/подмену контекста и сброс контекста после транзакции.
- CP-008 worker contract: `OutboxDispatcher.run_once` принимает worker connection factory и allowlist обработчиков по `event_type`. Claim lease коммитится до вызова handler; handler effect, inbox key и completion атомарны. Ошибка откатывает handler-транзакцию и сохраняет лишь безопасный `error_code`; при потере lease повторного изменения нет.
- Synthetic tests реализуют команду создания fixture + audit/outbox в одной tenant transaction, сбой handler после изменения строки с rollback/retry, replay через inbox без повторного эффекта, отказ от неизвестной версии event type без вызова handler и запрет изменять строку tenant A событием tenant B.
- CP-006/007 предыдущий run [42057395294: PASS](https://github.com/Simplkz/SIM/actions/runs/42057395294), 36/36 tests. Повторный полный контрактный run [42066982373: PASS](https://github.com/Simplkz/SIM/actions/runs/42066982373) на code commit `9c3ad75916e6f57b14c5fc6874c4fd137e1ab165`: lock/export, loopback-only Compose, PostgreSQL, Alembic upgrade/downgrade/re-upgrade, readiness и **47/47 tests**. Локальные Windows-тесты не запускались.
- **G1 technical recheck:** PASS в указанном synthetic scope для auth/session, identity RLS и audit/outbox worker contract. Это не внешнее security-аудиторское заключение и не разрешение принимать реальные данные. Полный G0 остаётся NOT PASSED; юридические, налоговые, infra/backup и независимые review-вопросы открыты. G1 record: `docs/decisions/G1-TECHNICAL-RECHECK-2026-11-05.md`.
- Ограничения: provider не выбран; authorization-code/PKCE, MFA, invites, recovery и onboarding отсутствуют; нет доменных таблиц/API и постоянного worker/scheduler; dead-letter retry доступен только мигратору; нет queue UI, внешнего WORM и независимого security review. Тесты доказывают только синтетические контракты.
- Владелец приложил визуальный ориентир SIMA для CP-009: тёмная navy-навигация и фиолетовые акценты. Адаптивный UI прошёл GitHub Actions; CP-011 подключил read-only tenant-scoped каталог и поставщиков через API. OIDC-вход и hosted Preview отсутствуют.
- Полный G0 и production readiness не пройдены. Не использовать реальные данные, пилот, staging или production.

## CP-009 — веб-каркас

- Feature branch: `codex/sima-cp009-web-shell-20261105`; draft [PR #5](https://github.com/Simplkz/SIM/pull/5), base CP-008 branch `codex/sima-cp008-audit-outbox-20261105`.
- Проверенный web code commit: `68ad70df879746ab44c075758df01d7ee7afabb5`.
- [GitHub Actions run 42072296247](https://github.com/Simplkz/SIM/actions/runs/42072296247): dependency install with pinned Node.js 26.13.0/npm 11.20.0 PASS; TypeScript PASS; Playwright **4/4 PASS** (RU/KZ labels, demo path/catalog empty state/exit, synthetic tenant switch clears page state, keyboard/mobile navigation and no horizontal overflow); Next.js 15.5.28 production build PASS.
- Superseded first web run [42071577770](https://github.com/Simplkz/SIM/actions/runs/42071577770) failed three browser assertions because of ambiguous selectors; assertions and mobile hidden-nav keyboard access were corrected and rerun successfully.
- CP-008 API baseline run [42067443096](https://github.com/Simplkz/SIM/actions/runs/42067443096): **47/47 tests PASS** before CP-009; no API files were changed in CP-009.
- Implemented: `apps/web` responsive Next.js shell, accessible navy/purple menu, RU/KZ label dictionary, overview and explicit catalog empty state, synthetic-only organization selector, page-local query reset, non-auth demo route and disabled SSO. No UI control calls the API or represents a real session.
- Not implemented: OIDC browser flow, provider setup, API/data loading, server-rendered tenant selection, catalog schema or CRUD, roles/permissions UI, notification service, domain operations, public Preview. Local machine/browser checks were not run; browser tests ran inside GitHub Actions only.
- No `main`, staging or production changes. Full G0 remains NOT PASSED; real data and pilot remain blocked.
## CP-010 — каталог (synthetic-only, read baseline implemented)

- **Владелец подтвердил правила:** 2026-11-05; contract: `docs/domain/CP-010-CATALOG-CONTRACT-PROPOSAL.md`.
- **Ветка/PR:** `codex/sima-cp010-catalog-contract-20261105`, draft [PR #6](https://github.com/Simplkz/SIM/pull/6), based on CP-009. Implementation code head `9b9559876f3fee81c5d5f84766923933fa5fa164`.
- **Схема:** migration `0005_catalog`; tenant-scoped categories/products, controlled units, typed attributes, exact package quantities, product-level GTIN checksum, composite tenant FKs and forced RLS. Products and categories have append-only revisions, monotonic revision checks, archive/restore and CP-008 audit/outbox events in a trusted tenant transaction.
- **API:** member-scoped GET for units/categories/products. Tenant context is verified server-side; query/body do not choose it. Same external 404 for missing and foreign products.
- **Write boundary:** the owner confirmed strict CP-007 read-only matrix on 2026-11-05. App role is SELECT-only; all catalog mutation endpoints return 403; no roles or grants were added. The proposed child revision design is in `docs/domain/CP-007-CATALOG-PERMISSIONS-AND-REVISION-DESIGN.md`; package/attribute write paths remain unimplemented; GTIN is product-level.
- **API CI:** [run 42084751141](https://github.com/Simplkz/SIM/actions/runs/42084751141), lock/export, loopback Compose, ephemeral PostgreSQL, migration upgrade/downgrade/re-upgrade, readiness, **60/60 unit/API/SQL tests passed**. Fixtures are synthetic and cleaned; CI removes its ephemeral volume.
- **Web CI:** [run 42084751170](https://github.com/Simplkz/SIM/actions/runs/42084751170), TypeScript passed, Playwright **4/4 passed**, Next.js production build passed for the unchanged CP-009 shell. This is not catalog UI/API acceptance.
- Local Windows tests and hosted Preview were not performed. No merge to main, staging, production, or public deployment. Full G0 remains NOT PASSED; real data and pilot remain blocked.
- **Next:** separately decide if/when to assign write grants; confirm packaging archive and attribute-definition evolution rules; then implement versioned child snapshots and authorized CRUD/UI. Close CP-002 legal/retention review before any real data.
## CP-007 catalog permission matrix decision

Owner confirmed the strict read-only matrix on 2026-11-05: verified tenant members read only that tenant’s shared catalog; unauthenticated/nonmembers and cross-tenant queries are denied; all writes and worker mutations remain denied; no application roles are introduced. See `docs/domain/CP-007-CATALOG-PERMISSIONS-AND-REVISION-DESIGN.md` for the design proposal.

## CP-011 — read-only API и веб-интеграция (synthetic-only)

Владелец подтвердил read-only матрицу CP-011. Миграции `0006_supplier_offers` и `0007_supplier_read_api` обеспечивают версионируемые предложения и чтение в tenant/legal-entity границах.

- API проверяет сессию и membership выбранного tenant; карточки поставщиков видны только внутри tenant. Версии предложений/MOQ/order-multiple доступны только при scope к связанной legal entity.
- Новый `GET /v1/legal-entities` возвращает только явно scoped entities активного tenant. RLS фикстура проверяет, что приложение не видит отдельную несвязанную entity того же tenant; чужой tenant также скрыт.
- `sima_app` имеет только EXECUTE на две `SECURITY DEFINER` функции с фиксированным `search_path`; прямого доступа к supplier tables нет, `sima_worker` grants отсутствуют. Идентификаторы скрыты, записи запрещены.
- Web выбирает tenant только из `GET /v1/auth/session`, затем проверяет его через `GET /v1/tenant-context`. Каталог/поставщики загружаются с `X-SIMA-Tenant-ID`; клиент проверяет, что ответы относятся к выбранному tenant, и сбрасывает данные/поиск/выборы при переключении.
- Offer prices сохраняются как decimal+currency и отображаются без конвертации. Запрос версий требует явного выбора supplier и scoped legal entity.
- Next rewrites проксируют same-origin `/v1/*` к optional server-side `SIMA_API_ORIGIN`; HTTPS обязателен вне loopback development. Провайдер OIDC не настроен, поэтому без сессии tenant и бизнес-данные не отображаются.
- Browser tests используют только route-mocked синтетические ответы: 401/no-data, tenant/entity выбор, каталог/поставщики/offer, поиск/очистка, tenant switch reset, пустые состояния, клавиатура и mobile 390px без горизонтального overflow.

Точные GitHub Actions на code commit `25b01606329ff3af867561a5f61ef7213759d1d9`:

- Web [run 42227899062: PASS](https://github.com/Simplkz/SIM/actions/runs/42227899062): pinned Node/npm, TypeScript, Playwright **4/4**, Next.js 15.5.28 production build.
- API [run 42227898735: PASS](https://github.com/Simplkz/SIM/actions/runs/42227898735): lock/export, loopback-only Compose/PostgreSQL, Alembic upgrade/downgrade/re-upgrade, **75/75 unit/API/SQL tests**.
- Исправленные предыдущие web CI ошибки: [42227139047](https://github.com/Simplkz/SIM/actions/runs/42227139047) — TS route matcher; [42227350146](https://github.com/Simplkz/SIM/actions/runs/42227350146) — неверный раздел/селектор в Playwright. Оба исправления проверены финальным passing run.
- Только GitHub-hosted CI выполнен; локальный Windows run, реальная cookie/OIDC сессия и hosted Preview не проверялись.

Ветка `codex/sima-cp011-web-readonly-20261106`, draft [PR #9](https://github.com/Simplkz/SIM/pull/9) stacked на PR #8. Последний code commit `25b01606329ff3af867561a5f61ef7213759d1d9`. PR #6/#7/#8 открыты как draft, GitHub показывал clean mergeable state, reviewer approvals и inline comments отсутствовали. Рекомендация: пока не сливать; после human review и явного владельческого одобрения пройти цепочку по порядку **#5 → #6 → #7 → #8 → #9**, обновляя base/rebase дочерних PR и повторяя CI. Слияния не выполнялись.

CP-002/003 открыты, полный G0 **NOT PASSED**. Не подключены OIDC provider, production hosting/Preview, CRUD, импорт файлов, идентификаторы, quote comparison, конвертация и закупочные операции. CP-012 parser/политика эксплуатации файлов остаются незавершёнными. Реальные данные/пилот/staging/production заблокированы.


## G0 evidence snapshot — 2026-11-06

A source-based service map and explicit unknowns are in [the G0 evidence register](compliance/G0-EVIDENCE-REGISTER-2026-11-06.md). The reviewed GitHub source supports only an intended local loopback Compose stack and synthetic GitHub Actions jobs; it does not establish a hosted provider, data region, vendor contract, active backup or account-level retention. The owner-approved LIMITED GO remains in force. CP-001 arithmetic has a canonical test fixture on this branch, but professional review, CP-002 legal/data sign-off, CP-003 provider selection, approved/achieved RPO/RTO, a restore rehearsal, owner identity/authority evidence, technical backup contact and measured metric baselines are still open. On the initial evidence commit 3d9b384eb54ee8e6194531d82121a1705a2e15ae, API run [42232704907](https://github.com/Simplkz/SIM/actions/runs/42232704907) passed 79/79 unit/API/SQL tests and the migration cycle; Web run [42232704962](https://github.com/Simplkz/SIM/actions/runs/42232704962) passed TypeScript, Playwright 4/4 and production build. No full G0 decision is recorded.

## CP-012a1 — CSV parser core in review

Feature branch `codex/sima-cp012-csv-parser-20261106` adds an in-memory, standard-library CSV parser and synthetic unit contracts. It supports UTF-8/BOM and explicitly selected Windows-1251; delimiter detection is restricted and ambiguity fails closed. Header/row shape and caller-supplied byte/row/column/cell limits are checked. Formula-like values remain inert strings, and parser errors do not include cell contents. There is no upload route, file storage, persistence, domain mapping, or import operation.

On code head `b525da5b172cec71a9f5af6124cfef077c41bc8d`, API [GitHub Actions run 42249905214: PASS](https://github.com/Simplkz/SIM/actions/runs/42249905214) passed lock/export, loopback-only Compose, the ephemeral PostgreSQL migration cycle and **95/95 synthetic unit/API/SQL tests**, including 16 CSV tests. Web [run 42249905353: PASS](https://github.com/Simplkz/SIM/actions/runs/42249905353) passed TypeScript, Playwright **4/4**, and Next.js production build. These are GitHub-hosted checks; no local Windows execution or hosted Preview was performed. XLSX and file operational controls remain unimplemented. This does not close CP-002/CP-003 or G0 and does not authorize real files, hosted storage, staging, production, or pilot.


## CP-012a2 — read-only XLSX parser (synthetic-only; GitHub CI PASS)

Feature branch codex/sima-cp012-xlsx-parser-20261106 is stacked on the verified CSV parser branch codex/sima-cp012-csv-parser-20261106; it does not merge #13 or update main. The implementation adds a pure in-memory OOXML ZIP preflight and explicitly selected, read-only worksheet iterator. All resource limits are mandatory caller input; no production defaults are established. Formula cells are marked as formulas with no value, so cached values cannot be consumed as verified data. Automated tests cover malformed/CRC-damaged/encrypted archives, traversal, duplicates, external relationships, DTD/entities, active/embedded content, limits, explicit sheet selection, false dimensions, formula caches, and shared-string count/index validation before the library call. A synthetic 100,000-data-row test reports time and traced peak memory. On parser-fix commit `11a0749deb355b6e5001185a6bf82ded1580f4f9`, GitHub-hosted API [run 42262102868: PASS](https://github.com/Simplkz/SIM/actions/runs/42262102868) verified `uv lock --check`, locked sync and hash-pinned export with no diff, loopback-only Compose, ephemeral PostgreSQL migration upgrade/downgrade/re-upgrade, readiness, and **117/117 synthetic unit/API/SQL tests**, including 22 XLSX parser tests. Its stress line was `rows=100001 archive_bytes=1242334 elapsed_ms=27537.8 peak_traced_bytes=14475068`; 100,001 includes the header plus 100,000 synthetic data rows. This is a GitHub-hosted measurement, not a production limit. Web [run 42262102953: PASS](https://github.com/Simplkz/SIM/actions/runs/42262102953) passed TypeScript, existing-shell Playwright 4/4, and the Next.js production build; it is not a browser-based workbook test. Earlier candidate runs 42256121020 (test fixtures) and 42257045461 (duplicate lock entry) failed and were corrected; these final successful runs supersede them. No local Windows run was performed. No hosted upload/storage/API/domain import, staging, production, Preview, real files, or client data were added. Full G0 remains NOT PASSED.


## M2 readiness — 1C:УТ + Accounting KZ baseline (2026-11-07)

Public official sources establish edition history checkpoints: UT KZ 2.2, 3.0 (2011), 3.1/3.2, 3.4 (2019); Accounting KZ 2.0 and 3.0 (2014). Public release examples researched: UT 3.4.5.21 (2026-07-09) and Accounting 3.0.75.1 (ITS 2026-10-14). This is not a complete list of every patch/build and does not identify any installed client. See the evidence links in README and [M2 readiness checklist](domain/M2-1C-ADAPTER-READINESS.md).

Per owner instruction, Simplkz is recorded as accountable technical owner/coordinator for this integration track; professional 1C certification/administrator capability is not evidenced. The selected target test setup is two isolated empty synthetic infobases at those proposed configuration releases, with platform versions first checked for vendor compatibility. Availability, licensing, region, exact platform builds and read-only users are **not confirmed**. Official UT demo is a reference option, not a verified paired sandbox.

Selected technical baseline for a future synthetic read test: standard 1C platform REST/OData, with least-privilege read-only account(s), minimal published objects, network allowlist and explicit negative write tests. Platform OData can modify data, so read-only access must be enforced and tested; OData support for the exact target configurations remains to be validated.

Accounting KZ is added to scope as a separate source, not as an automatic native UT↔Accounting data bridge. Vendor documentation shows sync/exchange for specific configuration pairs; compatibility for proposed UT 3.4.5.21 + Accounting 3.0.75.1 remains unverified. Recommended source ownership: UT for operational products/warehouses/balances/sales/returns; Accounting only for separately specified accounting facts after CP-002 review. No record merging by names/SKU/codes and no automatic bidirectional exchange.

No runtime adapter, actual 1C access, API, credentials, writeback, file, or synchronization exists. M2 remains NOT STARTED pending pair compatibility, a real isolated synthetic test environment, exact object mappings, grants/write-denial, CP-002/003 and G0. Full G0 remains NOT PASSED.


## M1-3 — source identity contract test

A focused synthetic test now exercises the M1-2 runtime normalizer with the same source product ID, code, and opaque revision under two separately trusted source-instance contexts and different explicit legal-entity mappings. It asserts that source instance, canonical legal-entity scope, and idempotency key remain distinct. This guards against accidental cross-source merging based on equal identifiers; it does not prove actual 1C behavior or integration.

No adapter, persistence, schema/API, permission, migration, formula, or 1C connection was added. Synthetic fixtures only; Full G0 remains **NOT PASSED**. Record exact API/Web Actions results for the final commit SHA below after completion.


## M1-3 source identity — verified CI

Draft PR [#18](https://github.com/Simplkz/SIM/pull/18) is stacked on `codex/sima-3.0-m2-1c-readiness-20261107`, not merged. Source head tested: `462f22eb9c78d2425fc6fce1aeca05f41cee6508`.

- API [run 42358201959: PASS](https://github.com/Simplkz/SIM/actions/runs/42358201959): lock/sync/export, loopback-only Compose, ephemeral PostgreSQL migration cycle, **152/152 synthetic tests**, including 35 M1 contract tests.
- Web [run 42358201870: PASS](https://github.com/Simplkz/SIM/actions/runs/42358201870): TypeScript, Playwright **4/4**, Next.js production build.

The new test keeps equal external ID/code/revision distinct across two trusted source-instance contexts and explicit legal-entity mappings. It does not test an adapter, actual 1C semantics, source authentication, persistence, or reconciliation. Only synthetic fixtures were used. No schema, API, permissions, migrations, financial formulas, or remote environments changed. Full G0 remains **NOT PASSED**.


## M1-4 — pure manual source mapping contract

Branch codex/sima-3.0-m1-4-manual-source-mapping-20261107 adds an in-memory contract for an explicit two-source product link. The mapping preserves both tenant/source-instance/source-record references and opaque source revisions; source IDs remain separate. Linking requires an explicit trusted alias from both source legal-entity scopes into the same canonical legal-entity scope. Automatic matching by SKU/code/name/barcode is absent. A source identity can belong to only one active link; revision changes do not evade that conflict.

Correction is represented as an appended revoke event retaining the original mapping snapshot and reason code. A corrected link receives new mapping/event IDs. Synthetic tests cover accepted link, preservation, tenant/entity boundaries, identity conflicts, duplicate IDs, event timestamps, revocation/history and correction. Exact CI results for the branch head will be recorded after completion.

This module does not authenticate actor/context, authorize mapping actions, persist events, handle concurrency, create a canonical product, or connect to 1C. No schema, API, adapter, permissions, migration, financial formula, or remote environment change. Full G0 remains NOT PASSED.


### M1-4 CI evidence

On source commit `71e3b0b92ff4b82dc25779908b2823d449feda2c`:
- API [run 42360183989: PASS](https://github.com/Simplkz/SIM/actions/runs/42360183989), **166/166** synthetic unit/API/SQL tests, lock/export checks, loopback-only Compose and migration cycle.
- Web [run 42360183983: PASS](https://github.com/Simplkz/SIM/actions/runs/42360183983), TypeScript, Playwright **4/4**, production build.

No local validation or real 1C operation is claimed. Draft PR #19 is unmerged. Full G0 remains NOT PASSED.


## M1-5 — competing source-mapping decisions

Found and closed a pure-contract replay gap: create-time validation rejected conflicts against an already updated history, but independent candidates based on the same stale history could be combined into two active mappings claiming the same source identity. Replay now rejects that combined history with a stable content-free error. Three synthetic tests cover a conflict on the opposite endpoint, concurrent decisions from the same snapshot, and competing corrections after a revocation; existing tests verify source revisions and prior events survive revocation.

This does not provide atomicity for future persistence. A later database design must define concurrency-safe uniqueness/transaction semantics. No schema, API, DB, authorization, adapter, source connection, permissions, or financial formula changes. New branch CI result to be recorded once complete.


### M1-5 CI results

On source head `93722abdf34dcb3a22bea3d40e69b6186797010b`, API [run 42360864986: PASS](https://github.com/Simplkz/SIM/actions/runs/42360864986), **169/169** synthetic unit/API/SQL tests plus lock/export, loopback Compose and migration-cycle checks. Web [run 42360865016: PASS](https://github.com/Simplkz/SIM/actions/runs/42360865016): TypeScript, Playwright 4/4, production build. Requested M1-4 Web CI on `02a4c0d0ff9dffc9d66933ca01d50c28aaf5025f` completed PASS at [run 42360391238](https://github.com/Simplkz/SIM/actions/runs/42360391238). No local or real 1C testing. Full G0 remains NOT PASSED.


## M1-6 — manual mapping confirmation design (documentation only)

Proposed future flow: explicit selection of two source records and an existing canonical target; review of tenant, mapped legal-entity scope, both source instances/IDs/revisions and target; explicit confirm tied to a preview fingerprint/history version; server-side recomputation before append. Revocation requires a controlled reason code and confirmation of the exact mapping, then appends a new event with the previous mapping snapshot. Actor comes from trusted auth context, timestamp from server UTC; command IDs are idempotent and digest-bound.

Proposed anti-repeat/competition requirements for any future persistent implementation: unique command/event IDs; one active mapping per tenant/source-instance/source-record identity; atomic recheck of both endpoints and expected history version; a losing stale request must refresh and reconfirm. This is not implemented and the current pure module is not an authorization boundary.

Open gates: CP-007 write permissions remain denied; decide single vs second-person confirmation, approval of canonical/legal-entity mappings, reason codes, actor pseudonymization/audit retention under CP-002, and a concurrency-safe persistence primitive. No code, tests, API, DB, migration, roles, 1C, or storage changes were made. Full G0 remains NOT PASSED.


## M1-7 — confirmation contract tests and G0 decision packet

Added a side-effect-free contract evaluator and synthetic tests for stale previews, stable command retries, command ID reuse with changed content, client actor/time rejection, separately supplied trusted attribution, active-link conflicts, and two competing previews. It returns only a validation intent/replay result; it does not apply a mapping or save receipts. No auth or trust boundary is implemented; CP-007 stays read-only.

A separate owner decision packet records options and evidence needed for CP-007 mapping permissions, second approval, legal-entity mapping governance, CP-002 audit retention, synthetic 1C test environments, recovery/infrastructure, G0 ownership and metrics. Owner chat responses dated 2026-11-07 now approve the future second-independent-confirmation principle and legal-entity mapping governance; they do not grant write permissions or implement a workflow. Legal/tax reviewers and a verified 1C environment remain open. Full G0 remains NOT PASSED.


### M1-7 CI result and correction

Tested source head `9503ed445891f456c299a5717a1dc898ded494cb`: API [run 42373811476: PASS](https://github.com/Simplkz/SIM/actions/runs/42373811476), **177/177** synthetic tests plus lock/export, loopback Compose and migration cycle; Web [run 42373811459: PASS](https://github.com/Simplkz/SIM/actions/runs/42373811459), TypeScript, Playwright 4/4, production build. The first API attempt [42373658250](https://github.com/Simplkz/SIM/actions/runs/42373658250) caught a literal backslash-n SyntaxError in a new test helper. The helper was corrected and the full API suite rerun successfully. No local or live 1C validation. Full G0 remains NOT PASSED.

## G0 evidence collection — status 2026-11-07

Prepared a fillable, non-authoritative evidence intake worksheet at `docs/compliance/G0-EVIDENCE-COLLECTION-WORKSHEET-2026-11-07.md`. It separates confirmed owner decisions from missing CP-001/002/003 evidence, reviewer appointments, service/region map, synthetic DR rehearsal, and isolated 1C test environment. No qualified reviewer, provider contract/region, backup restoration, or actual 1C environment has been evidenced. Owner responses were provided in chat, not as PR #22 comments/reviews. Do not store secrets, real customer data, credentials, or unredacted confidential documents in GitHub. Full G0 remains **NOT PASSED**.

### Owner-response reconciliation — 2026-11-07

The owner reconfirmed that CP-007 remains read-only: deny without session/membership; tenant member may read only that tenant's catalog; all catalog changes are denied; add no roles. On 2026-11-07 the owner also approved the future second-independent-confirmation principle and legal-entity mapping governance; these remain policy only, not write grants or an implemented approval flow. PR #22 has no owner comments/reviews because the answers were given in chat. Still pending: write-permission matrix, concrete mappings and workflow, audit-retention conclusion, qualified legal/tax reviewer appointments, customs-specialist decision, actual service/region/contracts, measured DR rehearsal, and an isolated 1C test environment. Full G0 remains **NOT PASSED**.

### Owner decisions and evidence status — 2026-11-07

The owner approved the future dual-control principle and proposed legal-entity mapping governance. These are policy decisions only: no write permission, role, mapping operation, or approval workflow is implemented. The owner directed audit retention to wait for counsel; no period is set. The RK lawyer and finance/tax specialist remain unassigned, customs-specialist need is unknown, and “owner/administrator” is recorded as the 1C environment responsibility label without evidence of a named 1C administrator or an actual isolated test environment. Required legal/finance opinions, service/region map, provider offers, measured DR rehearsal, and 1C version/isolation/access evidence remain open. Full G0 remains **NOT PASSED**.


### Owner-evidence reconciliation (2026-11-07)

The owner reports responsibility for the 1C environment as “owner/administrator”; this is not evidence that an infobase is provisioned or accessible. Public release examples UT KZ 3.4.5.21 and Accounting KZ 3.0.75.1 remain proposed targets only. Exact installed configuration/platform builds, published REST/OData objects and methods, read-only grants, and negative write-test results remain **Unknown / unverified**. M2 runtime remains **NOT STARTED**; see the exact owner evidence checklist in [M2 readiness](domain/M2-1C-ADAPTER-READINESS.md#exact-owner-evidence-still-required-before-m2-runtime-work). Full G0 remains **NOT PASSED**.


## M2 synthetic sync failure-after-checkpoint coverage

A synthetic-only follow-up adds two regression tests for failures after a prior successful full sync: failed full replacement and failed multi-page delta must leave the committed records, checkpoint, and prior last-success timestamp unchanged even when an earlier page was staged in memory. No production behavior, persistence, schema, roles, permissions, CP-007, or 1C adapter changes. Exact CI status is tracked in draft PR #28; no real 1C verification. M2 runtime remains blocked and Full G0 remains **NOT PASSED**.


### M2 atomicity regression verification (2026-11-07)

On code/test SHA `1f15450387de6ebda52622f366a08ede65420b97`, GitHub Actions passed: API [42402500327](https://github.com/Simplkz/SIM/actions/runs/42402500327), **203/203 Python tests** plus dependency lock/export, loopback-only Compose/PostgreSQL and Alembic cycle; Web [42402500459](https://github.com/Simplkz/SIM/actions/runs/42402500459), TypeScript, Playwright **4/4**, production build. This verifies the synthetic test suite only; no real 1C runtime. M2 runtime remains blocked and Full G0 remains **NOT PASSED**.


### M2 retry diagnostics — synthetic regression follow-up

Internal review identified inconsistent retry metadata on exhausted delta fetches: the delta error handler added total attempts while the full-sync path added retries. The feature branch `codex/sim-m2-retry-diagnostics-20261107` changes the delta handler to report retry count consistently and adds a synthetic failure-after-staging test. It verifies the failed run reports two retries after three attempts, keeps the prior records/checkpoint/last-success timestamp, and stores content-free diagnostic metadata. No real 1C runtime or persistent state was exercised. CP-007 remains read-only; M2 runtime remains blocked; Full G0 remains **NOT PASSED**. GitHub Actions verification is linked from the branch PR.


### M2 retry diagnostic verification (2026-11-07)

Code/test SHA `97808e01de1a7db67f8a5fd8b7a08f66f7219655`: API [run 42403640112](https://github.com/Simplkz/SIM/actions/runs/42403640112) passed lock/export, loopback-only Compose/PostgreSQL, Alembic cycle and **204/204 Python tests**; Web [run 42403640037](https://github.com/Simplkz/SIM/actions/runs/42403640037) passed TypeScript, Playwright **4/4** and production build. Synthetic CI only; no live 1C verification. Full G0 remains **NOT PASSED**.


### M2 concurrent call coverage — synthetic-only

Added two barrier-coordinated tests with four concurrent calls against the same synthetic engine: replayed full snapshots and repeated delta syncs following a completed full baseline. They verify records/revisions are inserted once, the checkpoint advances once, and each completed call remains in run diagnostics with a unique ID. No sync implementation or runtime integration was changed. CP-007 remains read-only; real 1C remains unconnected; Full G0 remains **NOT PASSED**. Exact GitHub Actions results are tracked on the draft branch PR.


### M2 concurrent sync call verification (2026-11-08)

Code/test SHA `f81154ad555ad9fa5f703c8274c528c362b04f31`: API [run 42405429015: PASS](https://github.com/Simplkz/SIM/actions/runs/42405429015), **206/206 Python tests**, dependency lock/export checks, loopback-only Compose/PostgreSQL, Alembic cycle; Web [run 42405429117: PASS](https://github.com/Simplkz/SIM/actions/runs/42405429117), TypeScript, Playwright **4/4**, production build. Barrier-coordinated parallel full/delta replay tests passed without duplicate logical records or checkpoint corruption and retained per-call diagnostics. No implementation change or confirmed defect. Synthetic-only; CP-007 read-only; no real 1C. Full G0 remains **NOT PASSED**. Final documentation-head workflow status is linked from draft PR #30.


### M2 mixed full/delta sync concurrency

The approved synthetic-only expectations are documented in [M2 mixed sync concurrency contract](domain/M2-MIXED-SYNC-CONCURRENCY-CONTRACT.md). Per-engine executions are linearized by the existing lock; tests force both full→delta and delta→full orders. A full replay with the same committed snapshot ID preserves a delta cursor already advanced from that snapshot; cursor strings remain opaque, and ordering across distinct snapshot IDs is unresolved.

On test SHA `8a2b1bbd3f6f7bd56f86a527dfe282082c3072f5`, API [run 42407620058](https://github.com/Simplkz/SIM/actions/runs/42407620058) ran 207 tests and failed one expected regression assertion in delta→full order: the same-snapshot replay rewound the cursor and counted a second checkpoint advance. The confirmed defect was fixed without changing ordering semantics for distinct snapshots. On fixed code/test SHA `b6214efa09306d95b8ba44b9e76aa038c193bd47`, API [run 42407779096: PASS](https://github.com/Simplkz/SIM/actions/runs/42407779096), **207/207 tests**, lock/export, loopback Compose/PostgreSQL, Alembic cycle. Both forced orders passed and retained diagnostics. Final documentation-head CI is linked from draft PR #31.

Synthetic only; no 1C runtime, persistence, schema, permissions, or CP-007 writes. Full G0 remains **NOT PASSED**.


### M2 mixed sync failure/success verification

The failure/success contract and both deterministic orders are recorded in [M2 mixed sync concurrency contract](domain/M2-MIXED-SYNC-CONCURRENCY-CONTRACT.md). The test captures state immediately before the queued operation begins fetching, verifies failed staging is discarded, then checks that the following success uses the correct cursor and retains both diagnostics.

On test SHA `8d360550eaf47a5bff3a2ebcbe725058138b6a7e`, API [run 42409178906](https://github.com/Simplkz/SIM/actions/runs/42409178906) ran 209 tests; one assertion failed because the test expected `record_validation_failed` instead of the contract's precise `source_revision_required_for_sync`. Both state-preservation cases passed; no implementation change was required. Corrected test SHA `1e891f87873027c9a63cc0a2dd2e158adddb2b3c`: API [run 42409462271: PASS](https://github.com/Simplkz/SIM/actions/runs/42409462271), **209/209 tests**, lock/export, loopback Compose/PostgreSQL, Alembic cycle. Final documentation-head results are linked from draft PR #32.

Synthetic only; CP-007 read-only; no real 1C. Full G0 remains **NOT PASSED**.


### M2 mixed sync outcome matrix — completed

Added the remaining two event-gated synthetic cases, as specified in [the concurrency contract](domain/M2-MIXED-SYNC-CONCURRENCY-CONTRACT.md): successful full replay followed by a delta retry failure, and successful delta followed by a staged full validation failure. Both verify the failed call leaves the state visible immediately before its turn unchanged, creates no duplicate/staged revisions, preserves checkpoint and last-success, and retains diagnostics for all calls.

Code/test SHA `184bd9b36ff79cc8863b93cbe005aed8e9dc44b2`: API [run 42411141065: PASS](https://github.com/Simplkz/SIM/actions/runs/42411141065), **211/211 tests**, lock/export, loopback-only Compose/PostgreSQL, Alembic cycle. Final documentation-head CI is linked from draft PR #33. Synthetic only; no behavior, API, schema, roles or CP-007 access changed. Full G0 remains **NOT PASSED**.


### M2 concurrent tenant isolation — synthetic-only

Two registry-resolved engines execute mixed full/delta sequences concurrently behind a shared barrier. Tenant A's successful full replay and failed staged delta leave its five rows and cursor 001 intact; tenant B's successful delta/full pair leaves its six tenant-tagged rows and cursor 002. Histories and last-success values are asserted per engine. No cross-tenant data, checkpoint or diagnostic sharing is observed in this in-memory test; this does not prove database RLS.

Test expectation corrections: API [run 42412625622](https://github.com/Simplkz/SIM/actions/runs/42412625622) failed because the test compared a successful replay's checkpoint timestamp to the original baseline; [run 42412840336](https://github.com/Simplkz/SIM/actions/runs/42412840336) failed because it expected last-success not to update after a successful full. No implementation defect was indicated. Corrected code/test SHA `bce39d975d8d127284cfce56fb809eaccf7d03a2`: API [run 42413123347: PASS](https://github.com/Simplkz/SIM/actions/runs/42413123347), **212/212 tests**, lock/export, loopback Compose/PostgreSQL, Alembic cycle. Final documentation-head CI is linked from draft PR #34.

Synthetic-only; CP-007 remains read-only; real 1C remains unconnected; Full G0 remains **NOT PASSED**.


## M2 follow-up — tenant-local diagnostic IDs (synthetic-only)

- [x] Зафиксировать контракт до теста: run ID уникален только внутри одного in-memory engine; совпадение между tenant допустимо и не должно смешивать диагностики.
- [x] Детерминированно запустить два tenant с одинаковым числом запусков и проверить идентичные локальные run ID, но раздельные mode/status/last-success entries в каждой истории.
- [x] Проверить API GitHub Actions для code/test SHA `988053c8d55a7c72771865383786534c951e482a`: [run 42416832481 PASS](https://github.com/Simplkz/SIM/actions/runs/42416832481).
- [x] Подтвердить review: дефект реализации не найден; только тест и документация.

Это in-memory synthetic contract; он не подтверждает уникальность ключей в БД и не является проверкой RLS. CP-007 read-only, схема, роли и permissions не менялись; реальной 1С и реальных данных нет. PR #35 — открытый draft поверх #34. Full G0 remains **NOT PASSED**.

Verification note: API run [42417009481: PASS](https://github.com/Simplkz/SIM/actions/runs/42417009481), **212/212 Python tests**; Web run [42417009389: PASS](https://github.com/Simplkz/SIM/actions/runs/42417009389), TypeScript, Playwright **4/4**, production build. Both tested documentation head `3ae2c5ba790502364f3a8a934fa7009f553f858e`; final branch-head checks are recorded in PR #35.

## M2 follow-up — diagnostic dashboard tenant boundary

- [x] Зафиксировать ожидаемое поведение для одинаковых fixture source IDs и tenant-local run IDs до теста.
- [x] Через аутентифицированный synthetic API проверить interleaved histories: tenant A full/delta success; tenant B delta failure/full success.
- [x] Проверить, что dashboard каждого tenant показывает только его статусы, last-success, checkpoint и записи, хотя run/source IDs совпадают.
- [x] API GitHub Actions для code/test SHA `e4cf08bb824f62f8053fbabc880aa7726f7b9f5e`: [run 42417783448 PASS](https://github.com/Simplkz/SIM/actions/runs/42417783448), **213/213 tests**, lock/export, loopback Compose/PostgreSQL, migration cycle.

Review не подтвердил defect реализации, runtime-поведение не менялось. Web workflow не запускался для backend/test/docs-only diff. Сценарий проверяет синтетический in-memory API/session boundary и не заменяет тест RLS/БД. CP-007 read-only; no real 1C or data. PR #36 open/draft. Full G0 remains **NOT PASSED**.

## M2 follow-up — session/tenant mismatch denial

- [x] Зафиксировать контракт до теста: разные session tenant и requested tenant должны быть отклонены до registry/engine access.
- [x] Проверить dashboard и sync с несовпадающей парой в обоих направлениях; ожидать `404 tenant_not_available`.
- [x] Сравнить полные состояния обоих tenant до и после: records, checkpoint, last-success, run diagnostics.
- [x] API [run 42454647170: PASS](https://github.com/Simplkz/SIM/actions/runs/42454647170), **214/214**, для code/test SHA `24ebe9c3c3a7e3f30d87c8d4bef74fe35b455c42`; lock/export, loopback Compose/PostgreSQL, migration cycle.

No implementation change; no defect confirmed. Synthetic API/session and in-memory test only, not database/RLS evidence. CP-007 remains read-only; no real 1C/data, schema, roles, permissions, main or deployment changes. PR #37 remains draft. Full G0 remains **NOT PASSED**.

## M2 follow-up — missing/unknown/unsuitable session denial

- [x] Record the fail-closed contract before the test: missing/unknown session → `401 authentication_required`; known session without requested-tenant membership → `404 tenant_not_available`.
- [x] Exercise dashboard and sync for each session condition, including both directions of tenant mismatch, with valid synthetic sync commands.
- [x] Seed two distinct tenant histories; verify invalid requests make zero `registry.engine_for` calls and preserve registry keys, engine identities, complete dashboards, records, checkpoint, last-success, and diagnostics.
- [x] Confirm review found no implementation defect; API/runtime behavior is unchanged.
- [x] API code/test SHA `4aa69e8b7f2bc19446beb95ea8483673bfdbde37`: [run 42456058399: PASS](https://github.com/Simplkz/SIM/actions/runs/42456058399), **215/215 Python tests**, lock/export checks, loopback-only Compose/PostgreSQL, Alembic cycle.
- [x] Documentation head `f94c5ae50fc7ea63c6c6983ac502e061c542baab`: API [run 42456293384: PASS](https://github.com/Simplkz/SIM/actions/runs/42456293384), 215/215; Web [run 42456293378: PASS](https://github.com/Simplkz/SIM/actions/runs/42456293378), TypeScript, Playwright 4/4, production build. Final-head rerun for this note-only update is linked in draft PR #38.

Synthetic FastAPI/session and in-memory-registry coverage only; it is not DB/RLS or production-auth evidence. CP-007 remains read-only; no real 1C, user data, schema, role, permission, main, merge or deployment change. Full G0 remains **NOT PASSED**. PR #38 remains open/draft on PR #37.

## M2 follow-up — synthetic route and SessionStore gates

- [x] Record route-gating outcomes before tests: disabled feature flag → both routes absent/404 in all environments; forbidden staging/production environments remain absent even if Settings is constructed directly with the flag on.
- [x] Verify enabled development/test routes without a SessionStore return 503 `authentication_not_configured` for dashboard and sync.
- [x] Instrument `registry.engine_for`; assert it is never called for missing SessionStore and the engine map remains empty. Assert no registry is installed for disabled or forbidden configurations.
- [x] Extend settings tests so enabling synthetic M2 is rejected in both staging and production.
- [x] API code/test SHA `a82488864e9065757916c6e556606a3a5d592b12`: [run 42457047026: PASS](https://github.com/Simplkz/SIM/actions/runs/42457047026), **216/216 tests**, lock/export, loopback Compose/PostgreSQL, Alembic cycle.
- [x] Web workflow was not triggered on the API/config/test-only SHA; final documentation-head Actions will be linked from draft PR #39.

No runtime defect confirmed and no runtime code changed. These synthetic configuration/API tests do not verify deployed configuration or production authentication. CP-007 remains read-only; no real 1C, real data, roles, schema, permissions, main, merge or deployment change. Full G0 remains **NOT PASSED**.

## M2 follow-up — SessionStore operational failure

- [x] Record current behavior before testing: existing `psycopg.OperationalError` from the session boundary remains unmapped and FastAPI returns generic 500 `Internal Server Error`; do not expose exception text.
- [x] Exercise valid synthetic dashboard and sync requests using an in-memory SessionStore fake that raises before yielding tenant context.
- [x] Instrument `registry.engine_for`; verify zero engine access and an empty registry engine map after each store failure.
- [x] Confirm no runtime defect requiring a behavior change; existing no-store 503 and SessionNotFound/TenantNotFound mappings remain unchanged.
- [x] API code/test SHA `642640625d2638b4c336758bcdfda3c9dad5080f`: [run 42458688053: PASS](https://github.com/Simplkz/SIM/actions/runs/42458688053), **217/217 tests**, lock/export, loopback Compose/PostgreSQL, Alembic cycle.
- [x] On documentation SHA `daaec05039a16944e7d4be56058667c7c30e2b45`, API [run 42458851926: PASS](https://github.com/Simplkz/SIM/actions/runs/42458851926) (**217/217**) and Web [run 42458851917: PASS](https://github.com/Simplkz/SIM/actions/runs/42458851917) (TypeScript, Playwright **4/4**, production build). A follow-up note-only commit records these results; final-head Actions are linked from draft PR #40.

Synthetic API containment only; no database outage/recovery, production policy, real 1C, CP-007 write access, roles, schema, permissions, main, merge or deployment was changed or verified. Full G0 remains **NOT PASSED**.


## M2 session transaction-exit failure guard — synthetic regression verified

Draft PR [#41](https://github.com/Simplkz/SIM/pull/41), based on #40, uses a synthetic SessionStore context manager that yields a valid tenant and raises the existing `psycopg.OperationalError` only while exiting. The expected contract is the existing generic HTTP 500 without exception detail, and no registry/engine effects for either dashboard or sync.

The pre-fix test-only SHA `945f8108d78d5a291c9afcb466bb19acc69cfaef` exposed a confirmed defect: [API run 42459846557](https://github.com/Simplkz/SIM/actions/runs/42459846557) failed only the new assertion after 218 tests ran; both routes accessed the engine, and sync left in-memory effects before the context exit failed. Runtime code was changed narrowly so tenant verification returns only after `tenant_transaction` exits successfully; handlers then access the registry. No exception mapping was added.

- Fixed source SHA: `98a22efdd6179aebff049c28c499c7a27392a62e`.
- API [run 42459992649: PASS](https://github.com/Simplkz/SIM/actions/runs/42459992649): **218/218 tests**, 21.030 s; locked dependency/export, loopback-only Compose database/migration checks and synthetic API/core suite passed.
- Regression assertions: both routes return generic 500/no detail, `engine_for` is never called, and no tenant engine or sync records/checkpoint/run history are created.

The source and tests remain synthetic/in-memory. This does not establish a production session-store recovery or error-mapping SLA. No 1C connection, persistence change, schema, migration, role, permission, CP-007 write, real data or deployment. PR #41 stays draft/open; #26–#40 remain draft/open/unmerged. Full G0 remains **NOT PASSED**. At the docs-updated commit `af923b03dbf6fb447ad0ccac642c9dfc79f5c87f`, API Actions [42460325140: PASS](https://github.com/Simplkz/SIM/actions/runs/42460325140) and Web Actions [42460325004: PASS](https://github.com/Simplkz/SIM/actions/runs/42460325004). Web completed TypeScript, Playwright browser acceptance and production build; API completed lock/export, loopback Compose/migration checks and the 218-test suite.


## M2 SessionStore failure-phase tests — entry/body/exit fail-closed

Draft PR [#42](https://github.com/Simplkz/SIM/pull/42) adds the contract before tests and covers the missing post-yield context-consumption failure. At SHA `cc5d2800cc3007137e2fc6830e3924613e597c96`, API [run 42461106394: PASS](https://github.com/Simplkz/SIM/actions/runs/42461106394) completed **219/219 tests** in 27.185 s. Locked dependency/export and loopback Compose/migration checks also passed.

The synthetic test raises existing `psycopg.OperationalError` from the yielded context's `tenant_id` access and checks both dashboard and valid full-sync requests: generic HTTP 500 body, no exception-text disclosure, zero `registry.engine_for` calls, empty engine map. Existing tests cover entry (`SessionNotFound` 401, `TenantNotFound` 404, operational error generic 500) and exit operational error. No defect was found at body consumption; runtime code was not changed.

No actual 1C, real data, schema, permissions, roles, CP-007 write access or deployment. PR #42 remains draft/open, based on #41; Full G0 remains **NOT PASSED**.

## M2 post-session engine failure atomicity — synthetic API verification

Draft PR [#43](https://github.com/Simplkz/SIM/pull/43) adds only synthetic API tests and the predeclared contract. At code/test SHA `0fbc03c5d95aa172f8a827985bb3bc0edca7d53e`, API Actions [run 42462407236: PASS](https://github.com/Simplkz/SIM/actions/runs/42462407236) completed **222/222 tests** in 37.368 s; the push run [42462403836](https://github.com/Simplkz/SIM/actions/runs/42462403836) also passed. Coverage: uncaught engine-factory and dashboard-read IntegrationError failures stay generic and do not mutate state; existing diagnostics survive a dashboard-read failure; sync retry exhaustion before first accepted page and after staged delta data retains safe diagnostics while committing zero records and preserving records, checkpoint and last-success. No runtime defect found; no runtime code changed. Web was not triggered for this API/test/contract-only SHA; final-head checks are recorded in PR #43.

Synthetic-only; no 1C/runtime adapter, data, CP-007 change, roles, permissions, schema, main, merge or deployment. PR #26–#43 remain open/draft and Full G0 remains **NOT PASSED**.

## M2 post-commit sync response delivery failure — synthetic verification

Draft PR [#44](https://github.com/Simplkz/SIM/pull/44) documents the contract before tests. In the synthetic ASGI harness a send failure occurs after sync has committed and emitted a 200 response start but before the response body is delivered. The committed state and successful run diagnostic remain authoritative; no failed transport diagnostic is fabricated. A retry is a new request because there is no idempotency key. The full retry of the same fixture snapshot preserves records and the advanced cursor; the delta retry resumes at cursor 002, inserts zero records from the fixture's empty terminal page, and records a second successful run.

API code/test SHA `46540c161797520210b4e26f595e2677b8fe4c90`: [run 42463671441: PASS](https://github.com/Simplkz/SIM/actions/runs/42463671441), **224/224 tests** in 26.038 s; same-SHA push run [42463666661](https://github.com/Simplkz/SIM/actions/runs/42463666661) also passed. No runtime defect found and no runtime code changed. Web was not triggered for API/test/contract-only changes; final docs-head checks are linked from PR #44.

No 1C, real data, persistence, idempotency-key API, CP-007 write access, roles, schema or permissions. PR #26–#44 remain open draft; Full G0 remains **NOT PASSED**.

## M2 sync request idempotency — owner baseline and unresolved contract (2026-11-08)

**Owner-approved design baseline:** a request idempotency key is required before client automatic retries that promise replay of the same logical result. Scope: verified tenant + trusted source instance + operation family + key. Minimal future metadata: scope, key digest, request fingerprint, status, result reference/ID and timestamps; no source payload. Exact retention waits for CP-002/CP-003.

**Proposal only:** changed fingerprint returns a content-free conflict without engine access/state mutation; concurrent identical requests share one execution and either wait/join or receive a bounded in-progress response; completed retries return the same status/result reference without a second run or diagnostic. These response semantics are not approved or implemented.

**Still open:** exact fingerprint inputs, conflict status/code, in-progress response and timeout, result-reference read contract, TTL/tombstone, transaction atomicity and crash recovery. No API, schema, persistence or runtime change. CP-007 read-only; Full G0 remains **NOT PASSED**.


## Preview API diagnosis — 2026-11-08

The protected Vercel Preview was checked on PR #47 head `19a235bd4124e7051d111538e96d2e54a06d1c79`. The Vercel project builds `apps/web`, has no environment variables, and has no `SIMA_API_ORIGIN`. The Next.js rewrite returns no `/v1/*` route when that server setting is absent. Direct same-origin `GET /v1/auth/session` returned the Next.js 404 page; the workspace session bootstrap maps any response other than API 401/503 to its generic “Не удалось связаться с SIM API” state. FastAPI exists under `apps/api` but is not deployed in this Vercel project. Browser OIDC/session is not configured.

The first verification plan is a GitHub-hosted CI-only synthetic integration using the existing API test harness, loopback-only API origin, ephemeral fixtures, and Playwright; no credentials or hosted backend. A hosted API Preview remains blocked pending CP-002/CP-003 hosting/region and secret-handling decisions plus a synthetic test-session strategy. Do not enable the M2 synthetic flag in hosted Preview: current code permits it only in development/test and still requires a verified tenant session. See [the detailed diagnosis and plan](ops/PREVIEW-API-DIAGNOSIS-2026-11-08.md).

No API, schema, permissions, CP-007, OIDC, 1C or data changes. API connectivity is **not verified**. PR #47 remains open/draft; PR #48 is a documentation-only draft stacked on #47. Full G0 remains **NOT PASSED**.


## M2 synthetic browser-to-FastAPI loopback acceptance — 2026-11-08

A new CI-only Playwright test exercises the existing Next.js same-origin rewrite to a real FastAPI process bound to loopback. The API process uses a test-only in-memory session store and synthetic M2 fixture; it is not an OIDC flow or hosted integration. The check covers anonymous fail-closed responses, tenant-A reads, cross-tenant denial, independent empty tenant-B state, and no change to tenant-A data after denial. The browser cookie clears in a finally block; Playwright owns both loopback processes and tears them down at run end. No DB or persistent test fixture is used.

No API runtime, schema, migrations, roles, permissions, CP-007, OIDC, 1C, or remote environment configuration changed. Implementation SHA bff7aa825f3f55ba5588c2d7c9dd7fbac1f6d7db passed exact-SHA checks: Web [run 42473783540](https://github.com/Simplkz/SIM/actions/runs/42473783540) — TypeScript, browser acceptance (5/5 passed, including the loopback test), and production build; API [run 42473783562](https://github.com/Simplkz/SIM/actions/runs/42473783562) — locked dependency/export checks, loopback Compose/migration cycle, and 224/224 synthetic tests in 36.756s. A subsequent documentation-only head receives its own Web workflow; the API workflow does not run for docs-only paths. Full G0 remains **NOT PASSED**.


## M2 synthetic browser sync POST through same-origin rewrite — 2026-11-08

Added a CI-only Playwright scenario that sends a synthetic full-sync POST through Next.js `/v1` rewrite to the loopback FastAPI harness. It checks successful scoped sync, the no-store directive, unchanged canonical record set and checkpoint, one appended run diagnostic, 404 for a foreign tenant before engine effects, unchanged tenant-A dashboard after rejection, and empty tenant-B state. Browser cookies clear in `finally`; the harness remains test-only, in-memory, and synthetic.

Implementation head `752ac14b462b1c226373e5a1ed40b4f5ca46d347`: Web [run 42488057235](https://github.com/Simplkz/SIM/actions/runs/42488057235) passed TypeScript, 6 Playwright tests (15.3 s), and production build. Initial run [42487761907](https://github.com/Simplkz/SIM/actions/runs/42487761907) failed only because the browser combined duplicate `Cache-Control: no-store` directives; the assertion now checks for the directive robustly. No API runtime change. This does not verify OIDC, hosted API, persistent DB/RLS, or real 1C. PR #50 remains draft on #49; Full G0 remains **NOT PASSED**.


## CP-009 Preview missing-route state — 2026-11-08

Observed in the PR #50 Preview: `/v1/auth/session` rendered a Next.js 404 while the workspace title incorrectly stated that no authorized session existed. The UI now reports a missing SIM API route for this specific session endpoint response, keeps organization selection disabled, and shows no tenant/business records. The 404 regression test uses synthetic HTML; the 401 unauthenticated and 503 not-configured states remain distinct.

Code SHA `285d60e2a0bc8ceb64189d209c95191e5dd124f1`: Web [run 42489721668](https://github.com/Simplkz/SIM/actions/runs/42489721668) passed TypeScript, 7 Playwright tests (18.8 s), and production build. This is a UI state improvement only; Preview API connectivity, OIDC, DB/RLS, and tenant authorization were not verified. PR #51 remains draft on #50. Full G0 remains **NOT PASSED**.


### Final correction — missing API route status — 2026-11-08

The first browser follow-up found that the header/status chip still labelled the unavailable Preview as “session not found” even though the banner reported the missing API route. The final code maps the workspace label and status chip consistently; the 401 label is retained only for the unauthenticated state. The regression test checks that the stale label is absent and that no organization/business data is shown.

Intermediate runs: [42490359242](https://github.com/Simplkz/SIM/actions/runs/42490359242) failed on an ambiguous test locator after the API title appeared in both header and banner; [42490579840](https://github.com/Simplkz/SIM/actions/runs/42490579840) caught the stale status-chip label. Both were addressed without API/runtime changes. Final code SHA `f47a5475a76c051874f7771974095c54e7c2b2e4` passed Web [run 42490818678](https://github.com/Simplkz/SIM/actions/runs/42490818678): TypeScript, 7 Playwright tests (16.2 s), production build. PR #51 remains draft; Full G0 remains **NOT PASSED**.


## CP-009 — server-session retry

Added a keyboard-accessible retry action for unavailable, unconfigured, and missing session API states. It repeats only same-origin `GET /v1/auth/session`, clears client-side tenant/catalog/supplier state, disables organization selection while checking, and shows no business data until the server confirms a session. RU/KZ labels are provided.

Web Actions for implementation SHA `e25b23e46f72af83281315836f1200b93113bb2d`: [run 42492600596 — PASS](https://github.com/Simplkz/SIM/actions/runs/42492600596). TypeScript passed; Playwright **8/8** (22.0 s); production build passed. Synthetic browser coverage includes recovery after network failure, no stale tenant/business records while unavailable or rechecking, keyboard activation, and one in-flight retry.

Only web UI/CSS and synthetic browser tests changed. No API, OIDC, CP-007, schema, roles, permissions, 1C, or remote environment changes. PR #52 remains draft on #51; PR #49–#51 remain open/draft. Full G0 remains **NOT PASSED**.


## CP-009 retry accessibility and Vercel branch exclusion

Focused review of PR #52 found the retry flow fail-closed: it rechecks only the existing session endpoint and leaves organization selection disabled until server validation. The follow-up places the retry control outside the live status region.

Six synthetic browser cases cover 404, 503, and network failure on desktop and mobile widths in light color scheme. Assertions cover button visibility/name, keyboard Tab and Enter, readable text/focus contrast, target bounds, no horizontal overflow, successful retry, GET-only session requests, and no automatic tenant selection or business data.

The feature branch is excluded from Vercel automatic deployments with a branch-specific `git.deploymentEnabled: false` entry in `apps/web/vercel.json`; GitHub Actions remains enabled for push. Vercel’s official Git configuration documents this branch mapping. GitHub showed the Web Actions run and no Vercel status/check or new bot deployment comment for the code SHA; direct Vercel deployment inventory was not available through the GitHub connector.

Implementation SHA `77b6fb651b4b987e9960e773d3de2c8c8d347bab`: [Web run 42494579641 — PASS](https://github.com/Simplkz/SIM/actions/runs/42494579641), TypeScript, Playwright **14/14** (35.4 s), production build. CI build only; no deployment was requested.

No OIDC, 1C, real data, API, CP-007, schema, roles, or permissions changes. [PR #53](https://github.com/Simplkz/SIM/pull/53) is open and ready for review, stacked on PR #52; PR #49–#52 remain open/draft. No merge or deployment occurred. Full G0 remains **NOT PASSED**.


## CP-009 — RU/KZ keyboard skip link (2026-11-08)

The workspace skip link now reads from the locale dictionary: Russian “Перейти к основному содержимому” or Kazakh “Негізгі мазмұнға өту”. The synthetic Playwright case verifies each accessible name, keyboard focus and Enter navigation to `#main-content` after switching locale. It runs against a synthetic 401 session without tenant data.

The exact feature branch `codex/sim-cp009-localized-skip-link-20261108` has `git.deploymentEnabled: false` in `apps/web/vercel.json`; this branch rule does not disable GitHub Actions. GitHub showed Actions checks and no Vercel check/status for the head. The GitHub connector did not expose the Vercel deployment inventory.

Implementation SHA `f67b7abff06a93e180ccf1eecf8ee3f76eee975c`: push Web run [42499151401 — PASS](https://github.com/Simplkz/SIM/actions/runs/42499151401) and PR Web run [42499491490 — PASS](https://github.com/Simplkz/SIM/actions/runs/42499491490), both on this SHA: TypeScript, **15/15 Playwright tests** (35.2 s push; 35.9 s PR), production build.

Draft [PR #54](https://github.com/Simplkz/SIM/pull/54) is stacked on [PR #53](https://github.com/Simplkz/SIM/pull/53); PR #53 remains open/ready for review, PR #49–#52 remain open/draft. No merge, OIDC, 1C, real-data, API, CP-007, schema, role, permission, Preview, staging or production work. Full G0 remains **NOT PASSED**.


## CP-009 — RU/KZ switcher and responsive navigation keyboard access (2026-11-08)

Synthetic Playwright scenarios cover the language switcher and navigation at phone (390px), tablet (768px), and desktop (1280px): keyboard focus, Enter/Space, focus visibility, mobile/tablet menu interaction, section selection, and overflow. They uncovered focus loss after Escape closes the menu on phone and tablet. The fix returns focus to the toggle only when Escape dismisses an open mobile/tablet menu.

The exact branch `codex/sim-cp009-keyboard-nav-a11y-20261108` is excluded from Vercel automatic deployment by an exact-branch `git.deploymentEnabled: false` entry. GitHub showed Actions checks but no Vercel check/status; deployment inventory is unavailable through the GitHub connector.

Initial run [42500594238](https://github.com/Simplkz/SIM/actions/runs/42500594238): **21 passed, 2 failed** on focus restoration. Fixed implementation SHA `14c89dce9431e72153d2db47477a8d82ea150e91`: push run [42500896159 — PASS](https://github.com/Simplkz/SIM/actions/runs/42500896159) and PR run [42501098345 — PASS](https://github.com/Simplkz/SIM/actions/runs/42501098345); each passed TypeScript, **23/23 Playwright tests**, and production build.

Draft [PR #55](https://github.com/Simplkz/SIM/pull/55) is stacked on [PR #54](https://github.com/Simplkz/SIM/pull/54), which remains draft. PR #53 is open/ready; PR #49–#52 remain draft/open. No merge, deployment, OIDC, 1C, real data, API, CP-007, schema, roles or permissions changes. Full G0 remains **NOT PASSED**.


## CP-009 — mobile navigation focus handoff (2026-11-08)

Confirmed defect: selecting a navigation section with the keyboard closed the phone/tablet sidebar while focus became inactive. The sidebar navigation now focuses the selected section's heading after render on phone/tablet, with a visible focus style. Desktop navigation remains unchanged.

Synthetic Playwright on 390px and 768px checks keyboard activation, drawer close, focus on the selected heading, and visible focus. Initial run [42502002679](https://github.com/Simplkz/SIM/actions/runs/42502002679): **23 passed, 2 failed** on inactive heading focus. Fixed implementation SHA `a03ef3aa43f16b0db08a7802355a7b5c03da7b0d`: push run [42502361001 — PASS](https://github.com/Simplkz/SIM/actions/runs/42502361001) and PR run [42502588804 — PASS](https://github.com/Simplkz/SIM/actions/runs/42502588804); each passed TypeScript, **25/25 Playwright**, and production build.

The exact branch `codex/sim-cp009-nav-focus-20261108` has Vercel automatic deployments disabled; GitHub showed Actions checks but no Vercel check/status. Deployment inventory is unavailable through the GitHub connector.

Draft [PR #56](https://github.com/Simplkz/SIM/pull/56) is stacked on draft [PR #55](https://github.com/Simplkz/SIM/pull/55). PR #49–#55 remain open/unmerged; PR #53 is ready for review. No deployment, API, CP-007, schema, roles, permissions, OIDC, 1C, or real-data change. Full G0 remains **NOT PASSED**.



## CP-009 — all-section phone/tablet keyboard focus

- [x] Extend synthetic Playwright coverage to Overview, Catalog, and Suppliers at phone (390px) and tablet (768px), checking initial selection and re-selection of the active item.
- [x] Confirm focus lands on the selected visible section heading with the existing focus indicator. All six scenarios passed; no new runtime defect was found and no runtime code changed.
- [x] Code/test SHA `a42dcf1156bd998aa452eecfc4856087c478e52f`: push run [42504541016 PASS](https://github.com/Simplkz/SIM/actions/runs/42504541016) and PR run [42504808416 PASS](https://github.com/Simplkz/SIM/actions/runs/42504808416); TypeScript, 29/29 Playwright, production build.
- [x] Preserve exact-branch Vercel exclusion `codex/sim-cp009-nav-all-sections-20261108`; no Preview deployment.
- [x] Draft [PR #57](https://github.com/Simplkz/SIM/pull/57) stacks on draft PR #56. Full G0 remains **NOT PASSED**.


## CP-006 follow-up — Keycloak browser OIDC (synthetic-only)

Текущая feature-ветка codex/sim-keycloak-oidc-20261108 добавляет браузерный Authorization Code Flow с PKCE S256 поверх существующих FastAPI session, issuer+sub identity mapping и tenant/membership/RLS границ. Вход направляет пользователя в Keycloak, callback обменивает code только сервером, проверяет подписанный ID token и создаёт opaque HttpOnly cookie. К существующей схеме и старым challenge/session routes сохраняется совместимость.

- Keycloak закреплён на 26.8.2, realm sim-dev и client sim-web; local Compose профиль и отдельная Keycloak PostgreSQL база публикуются только на loopback.
- Синтетический fixture создаёт одну тестовую identity, tenant, legal entity и membership; login не создаёт membership и не выдаёт permissions. Доступные tenant возвращает только API по существующему серверному session/RLS пути.
- PKCE verifier/state cookies короткоживущие, HttpOnly; приложение не использует localStorage для токенов. Logout отзывает SIM server session и выполняет RP-Initiated Logout с фиксированным callback.
- Unit/contract и API database tests покрывают issuer/audience/azp/expiry/nonce, PKCE, replay state, одноразовое состояние, безопасные cookies, logout/revoke и content-free logs. Отдельный GitHub Actions workflow запускает настоящий локальный Keycloak container с синтетической БД/identity и browser E2E; результаты будут записаны только по фактическому итоговому SHA.
- На этом этапе неизвестно, когда будут закрыты CP-002/CP-003; durable auth audit retention, Keycloak back-channel logout и refresh-token flow остаются открытыми. SSO login сам по себе не подтверждает юридическую или инфраструктурную готовность.

Full G0 остаётся **NOT PASSED**; M2 Runtime — **BLOCKED**. Не подключаются реальные данные/1С и не выполняются Preview, staging или production deployment.

## CP-006 — Keycloak OIDC: результат и блокеры (2026-11-09)

**Состояние:** код и synthetic CI harness добавлены в draft PR #58; работающий browser login пока **не подтверждён**.

- Ветка: `codex/sim-keycloak-oidc-20261108`; база: `codex/sim-cp009-nav-all-sections-20261108`; исходный implementation head: `c706c42171eeb35d009bd948d465ba138293e981`.
- Локальная конфигурация предназначена только для synthetic Keycloak `sim-dev`, client `sim-web`; loopback Compose использует отдельную Keycloak Postgres. Секреты не коммитились.
- Сохранены прежние issuer+sub identity, server session, tenant membership и RLS; login сам не создаёт пользователя/member/tenant и не выдаёт SIM permissions.
- API на SHA `543ec4959887d2b8d27cc7a95008428561be3368`: [run 42511627748 PASS](https://github.com/Simplkz/SIM/actions/runs/42511627748), 237/237 тестов и lock/export/loopback migration checks.
- Web на том же SHA: [run 42511627655 PASS](https://github.com/Simplkz/SIM/actions/runs/42511627655), TypeScript, 30/30 Playwright, production build.
- Keycloak E2E на SHA `2ff99a92e6ab2784139451c3edfbeb32ef5e5b27`: [run 42511630626 FAIL](https://github.com/Simplkz/SIM/actions/runs/42511630626). Keycloak, отдельная БД и API стартовали; login не дошёл до callback SIM, Playwright истёк при ожидании ответа `/v1/auth/callback`; очистка изолированных CI volumes прошла. На `c706c42171eeb35d009bd948d465ba138293e981` добавлен safe diagnostic output для следующего запуска, но этот запуск заблокирован.
- Точные PR проверки на исходном head `c706c42171eeb35d009bd948d465ba138293e981`: Web [42512210568](https://github.com/Simplkz/SIM/actions/runs/42512210568), Keycloak [42512210600](https://github.com/Simplkz/SIM/actions/runs/42512210600), API [42512210616](https://github.com/Simplkz/SIM/actions/runs/42512210616) не стартовали из-за GitHub billing/spending-limit сообщения. Они не являются результатами выполнения тестов.
- Самая свежая полностью прошедшая пара API/Web относится к предыдущему SHA `543ec4959887d2b8d27cc7a95008428561be3368`; её нельзя переносить на текущий head как подтверждение.
- Exact-branch Vercel exclusion сохранено; deployment не запускался.

**Дальше:** восстановить возможность запускать GitHub Actions, выполнить три workflow на новом точном head и расследовать очищенную диагностику Keycloak login/callback. До успешного browser E2E не заявлять интеграцию как работающий вход. CP-002/CP-003, эксплуатационная retention-политика и back-channel logout остаются открытыми. CP-007 остаётся read-only; Full G0 = **NOT PASSED**; M2 Runtime = **BLOCKED**.

### Дополнение по документационному head 2c0dd6b490c8b6c8b71545aa1a1f9f4f749d831a

GitHub повторно создал Web, Keycloak и API PR checks для этого SHA: [Web 42513070382](https://github.com/Simplkz/SIM/actions/runs/42513070382), [Keycloak 42513070238](https://github.com/Simplkz/SIM/actions/runs/42513070238), [API 42513070243](https://github.com/Simplkz/SIM/actions/runs/42513070243). Все завершились как failure до запуска job по причине account payments/spending limit; в каждом — ноль выполненных steps. Это инфраструктурная блокировка запуска, а не результат тестов. Последний подтверждённый исходный code head остаётся c706c42171eeb35d009bd948d465ba138293e981; для него ранее зафиксирован тот же billing blocker.

### Последняя проверка exact head 7be3d11e6b3390f61cb428adb2e6d8409082ea41

PR checks [Web 42513266287](https://github.com/Simplkz/SIM/actions/runs/42513266287), [Keycloak 42513266235](https://github.com/Simplkz/SIM/actions/runs/42513266235) и [API 42513266051](https://github.com/Simplkz/SIM/actions/runs/42513266051) завершились до выполнения job с сообщением GitHub о неуспешном недавнем платеже аккаунта или превышенном spending limit. Проверены аннотации всех трёх check runs; ни один test/build step не выполнялся. Это не кодовые тестовые ошибки и не pass. Изменения после исходного implementation SHA c706c42171eeb35d009bd948d465ba138293e981 — только документация.
