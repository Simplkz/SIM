# SIMA — реестр CP-задач

SIMA развивается отдельно от CostPilot. Blueprint находится в `docs/blueprint/SIMA-02-CODEX-PLAN.md`. Статусы ниже описывают SIMA, а не готовность legacy-функций CostPilot.

| ID | Тема | Статус | Блокер/результат |
|---|---|---|---|
| CP-001 | Паспорт R1 и контрольные кейсы | Сегмент/R1, три metrics и source-of-truth mapping подтверждены; частично открыт | Уточнить baseline/targets и field-level version/override; выбрать FX source/date convention; проверить KZ-01/EA-01/IM-01 и их expected results с бухгалтером/налоговым специалистом. См. CP-002/012 review packet |
| CP-002 | Данные и правовые обязательства | Открыт; synthetic-only действует | Владелец координирует; квалифицированные юрист и бухгалтер/налоговый специалист не назначены; реальная data-map, регионы, processors, retention и sign-off не подтверждены. См. review packet `docs/compliance/CP-002-CP-012-CURRENCY-REVIEW-PACKET.md`; real data/AI/hosted pilot выключены |
| CP-003 | Стек и инфраструктура | Направление подтверждено владельцем (2026-11-05); инфра открыта | Назначить техвладельца и получить реальные предложения/стоимость/SLA/backup; не выбирать провайдера догадкой |
| G0 | Разрешение разработки | LIMITED GO для синтетической разработки; полный G0 NOT PASSED | Запись владельца 2026-11-05 разрешает код/contract tests только на synthetic data; клиентские данные, пилот и production заблокированы |
| CP-004 | Репозиторий и локальная среда | CI подтверждён (run 42038002409) | Lock/sync/export, 14/14 unit/ASGI tests, pinned Compose images, loopback ports и PostgreSQL/API smoke прошли; локальный Windows запуск не выполнялся |
| CP-005 | Базовая схема и контракты tenant/legal entity | Реализовано; strict CI PASS (run 42041397536) | Head `5000fc9208c35fc3753d1932e7bc47bf5e369a8a`; lock/export, миграционный цикл, Compose и 20/20 тестов прошли. Auth, RLS visibility и persistent audit/outbox исключены |
| CP-006 | Auth/OIDC | Baseline реализован; strict CI PASS (run 42057395294) | RS256/JWKS verification, nonce/state challenge, hashed sessions, logout and live-membership tenant context; 36/36 tests pass. Provider, authorization-code/PKCE, MFA, invites, recovery, onboarding and abuse controls remain open |
| CP-007 | Права и RLS | Identity baseline implemented; CP-008 worker-fixture recheck passed | FORCE RLS and read-only app grants on current identity/legal-entity tables; synthetic real-app-role tests cover cross-tenant/entity visibility, missing/spoofed context, transaction reset and membership revocation. CP-008 additionally proves one synthetic worker handler cannot mutate a foreign-tenant row; real domain data/jobs/files and their RLS policies do not yet exist |
| CP-008 | Постоянный аудит и outbox | Dispatcher/handler contract и synthetic event flow реализованы; CI PASS (run 42066982373); production этап не завершён | Append-only audit + transactional outbox; one-shot dispatcher; тесты commit/rollback, handler retry, inbox replay без дубля, отказ неизвестной версии события и межтенантный отказ; 47/47 tests. Нужны постоянный worker/scheduler, настоящие domain tables/handlers/API, одобренный admin retry и threat/retention review |
| G1 | Проверка основы | Технический recheck PASS в synthetic scope; полный sign-off открыт | Run 42066982373: 47/47, включая CP-006/007 и CP-008 dispatcher/version/replay/isolation contracts. Не является внешним security review или снятием G0; реальные данные/пилот остаются заблокированы |
| CP-009 | Веб-каркас | Реализован; GitHub Actions PASS (run 42072296247) | Web commit `68ad70df879746ab44c075758df01d7ee7afabb5`; pinned npm CI, TypeScript PASS, Playwright 4/4 PASS, Next 15.5.28 production build PASS. UI-only synthetic tenant switching/empty catalog; OIDC/API/domain forms absent; draft PR #5 |
| CP-010 | Каталог и единицы измерения | Read baseline реализован; GitHub CI PASS | `0005_catalog`, tenant RLS/composite FKs, controlled UOM, typed attributes, exact packages, product-level GTIN, immutable product/category revisions and audit. Latest API run 42087589504: 60/60; web run 42087589487: TypeScript, Playwright 4/4, production build. Writes stay denied; draft PR #6 |
| CP-011 | Поставщики и предложения | Контракт подтверждён; synthetic schema/contracts implemented; GitHub API CI PASS | Branch `codex/sima-cp011-supplier-offers-contract-20261106`, draft PR #7 over draft PR #6; API run 42171412623: 69/69 unit/API/SQL tests, migration cycle, lock/export, loopback Compose; Web run 42171412534: TypeScript, Playwright 4/4, production build. Owner-confirmed read matrix recorded in `docs/domain/CP-011-SUPPLIER-OFFER-CONTRACT-PROPOSAL.md`; API/grants remain disabled, all writes denied; real data blocked by G0 |
| CP-012–020 | Импорт, расчёты и закупки | CP-012 technical baseline owner-approved 2026-11-06; parser not implemented, resource caps and hosted storage gated by CP-002/CP-003 | Владелец утвердил форматы и базовые правила 2026-11-06; количественные caps — после synthetic stress test; hosted/persistent files ждут CP-002/CP-003. Review packet: `docs/compliance/CP-002-CP-012-CURRENCY-REVIEW-PACKET.md` |
| CP-021–025 | Эксплуатация и платный пилот | Не подтверждено | Коммерческие, юридические, backup/restore, безопасность и пилотная приёмка |
| CP-026–030 | Запасы, продажи, интеграции, аналитика | Не реализовано | Нужны источники данных, методы, tenant/legal boundaries и интеграционные решения |
| CP-031–033 | AI и автоматизация | Отложено | Не запускать без отдельной политики данных, риска, лимитов и ручного контроля |

## CP-009 web acceptance details

[GitHub Actions run 42072296247](https://github.com/Simplkz/SIMA/actions/runs/42072296247) passed on web code commit `68ad70df879746ab44c075758df01d7ee7afabb5`: TypeScript, 4/4 Playwright browser contracts, and Next.js production build. The browser run checks only synthetic interface state; it is not a real login, tenant authorization test, API integration test, or hosted Preview.

Draft PR: [#5](https://github.com/Simplkz/SIMA/pull/5), branch `codex/sima-cp009-web-shell-20261105`. No merge, main update, staging, production, or public deployment.
## CP-010 implementation status

Owner confirmed the catalog recommendations on 2026-11-05. Branch `codex/sima-cp010-catalog-contract-20261105`, draft [PR #6](https://github.com/Simplkz/SIMA/pull/6), is synthetic-only and remains unmerged.

API [run 42084751141](https://github.com/Simplkz/SIMA/actions/runs/42084751141) passed pinned lock/export checks, loopback-only Compose, ephemeral PostgreSQL, migration upgrade/downgrade/re-upgrade, readiness and **60/60 unit/API/SQL tests**. Web [run 42084751170](https://github.com/Simplkz/SIMA/actions/runs/42084751170) passed TypeScript, Playwright 4/4 and production build for the CP-009 shell. No hosted Preview is implied.

Products and categories have append-only revisions/audit; tenant membership and RLS are tested. Owner confirmed the strict CP-007 read-only matrix on 2026-11-05: verified members read only their tenant catalog; writes remain denied for everyone, and no roles are added. The package/attribute revision design is documented in `docs/domain/CP-007-CATALOG-PERMISSIONS-AND-REVISION-DESIGN.md`; grants, packaging archive, attribute schema evolution, CRUD/UI and imports remain future work. Local Windows tests were not run. Full G0 remains NOT PASSED; no real data, staging or production.

## CP-011 — поставщики: read-only API, synthetic-only

Ветка `codex/sima-cp011-supplier-read-api-20261106`, commit `071457eb9bd8c9f695c36548e464dc906bfdd782`, draft [PR #8](https://github.com/Simplkz/SIMA/pull/8), stacked поверх CP-011 schema PR #7.

Реализованы tenant-scoped карточки поставщиков и чтение immutable offer versions/quantity terms только для legal entity, на которую у пользователя есть scope. `sima_app` вызывает две SECURITY DEFINER функции с фиксированным `search_path`; прямой доступ к supplier tables и worker grants отсутствуют. Идентификаторы и все операции записи остаются закрыты.

GitHub Actions: run [42212358022](https://github.com/Simplkz/SIMA/actions/runs/42212358022) выявил 2 ошибки (неверное имя колонки quantity terms и сравнение UUID в mock); исправлено. Run [42212849913: PASS](https://github.com/Simplkz/SIMA/actions/runs/42212849913): lock/export, loopback-only Compose, PostgreSQL, migration upgrade/downgrade/re-upgrade и **74/74 unit/API/SQL tests**. Локальные и Web проверки, а также Preview не запускались.

UI, импорт, сравнение цен, валютная конвертация и закупочный workflow не реализованы. PR остаётся draft и не слит. Полный G0 остаётся NOT PASSED; работа только на синтетических данных, реальные данные, staging и production запрещены.
