# SIMA — реестр CP-задач

SIMA развивается отдельно от CostPilot. Blueprint находится в `docs/blueprint/SIMA-02-CODEX-PLAN.md`. Статусы ниже описывают SIMA, а не готовность legacy-функций CostPilot.

| ID | Тема | Статус | Блокер/результат |
|---|---|---|---|
| CP-001 | Паспорт R1 и контрольные кейсы | Сегмент/R1 подтверждены владельцем (2026-11-05); частично открыт | Зафиксировать source of truth, 2–3 метрики пользы и проверенные ожидаемые результаты 3 кейсов с бухгалтером/налоговым специалистом |
| CP-002 | Данные и правовые обязательства | Открыт; ограничение synthetic-only действует | Владелец координирует; квалифицированные юрист и бухгалтер не назначены, регионы/обработчики/retention не подтверждены; real data, AI и hosted pilot выключены |
| CP-003 | Стек и инфраструктура | Направление подтверждено владельцем (2026-11-05); инфра открыта | Назначить техвладельца и получить реальные предложения/стоимость/SLA/backup; не выбирать провайдера догадкой |
| G0 | Разрешение разработки | LIMITED GO для синтетической разработки; полный G0 NOT PASSED | Запись владельца 2026-11-05 разрешает код/contract tests только на synthetic data; клиентские данные, пилот и production заблокированы |
| CP-004 | Репозиторий и локальная среда | CI подтверждён (run 42038002409) | Lock/sync/export, 14/14 unit/ASGI tests, pinned Compose images, loopback ports и PostgreSQL/API smoke прошли; локальный Windows запуск не выполнялся |
| CP-005 | Базовая схема и контракты tenant/legal entity | Реализовано; strict CI PASS (run 42041397536) | Head `5000fc9208c35fc3753d1932e7bc47bf5e369a8a`; lock/export, миграционный цикл, Compose и 20/20 тестов прошли. Auth, RLS visibility и persistent audit/outbox исключены |
| CP-006 | Auth/OIDC | Baseline реализован; strict CI PASS (run 42057395294) | RS256/JWKS verification, nonce/state challenge, hashed sessions, logout and live-membership tenant context; 36/36 tests pass. Provider, authorization-code/PKCE, MFA, invites, recovery, onboarding and abuse controls remain open |
| CP-007 | Права и RLS | Identity baseline implemented; CP-008 worker-fixture recheck passed | FORCE RLS and read-only app grants on current identity/legal-entity tables; synthetic real-app-role tests cover cross-tenant/entity visibility, missing/spoofed context, transaction reset and membership revocation. CP-008 additionally proves one synthetic worker handler cannot mutate a foreign-tenant row; real domain data/jobs/files and their RLS policies do not yet exist |
| CP-008 | Постоянный аудит и outbox | Dispatcher/handler contract и synthetic event flow реализованы; CI PASS (run 42066982373); production этап не завершён | Append-only audit + transactional outbox; one-shot dispatcher; тесты commit/rollback, handler retry, inbox replay без дубля, отказ неизвестной версии события и межтенантный отказ; 47/47 tests. Нужны постоянный worker/scheduler, настоящие domain tables/handlers/API, одобренный admin retry и threat/retention review |
| G1 | Проверка основы | Технический recheck PASS в synthetic scope; полный sign-off открыт | Run 42066982373: 47/47, включая CP-006/007 и CP-008 dispatcher/version/replay/isolation contracts. Не является внешним security review или снятием G0; реальные данные/пилот остаются заблокированы |
| CP-009 | Веб-каркас | Реализован; GitHub Actions PASS (run 42072296247) | Web commit `68ad70df879746ab44c075758df01d7ee7afabb5`; pinned npm CI, TypeScript PASS, Playwright 4/4 PASS, Next 15.5.28 production build PASS. UI-only synthetic tenant switching/empty catalog; OIDC/API/domain forms absent; draft PR #5 |
| CP-010 | Каталог и единицы измерения | Доменный контракт подготовлен; ждёт подтверждения | Предложение `docs/domain/CP-010-CATALOG-CONTRACT-PROPOSAL.md`; миграции/API/tests не начаты до решения владельца; only synthetic fixtures after approval |
| CP-011–020 | Поставщики, импорт, расчёты и закупки | Не реализовано в SIMA | Продолжать по зависимостям blueprint и после CP-010/G2/G3 gates |
| CP-021–025 | Эксплуатация и платный пилот | Не подтверждено | Коммерческие, юридические, backup/restore, безопасность и пилотная приёмка |
| CP-026–030 | Запасы, продажи, интеграции, аналитика | Не реализовано | Нужны источники данных, методы, tenant/legal boundaries и интеграционные решения |
| CP-031–033 | AI и автоматизация | Отложено | Не запускать без отдельной политики данных, риска, лимитов и ручного контроля |

## CP-009 web acceptance details

[GitHub Actions run 42072296247](https://github.com/Simplkz/SIMA/actions/runs/42072296247) passed on web code commit `68ad70df879746ab44c075758df01d7ee7afabb5`: TypeScript, 4/4 Playwright browser contracts, and Next.js production build. The browser run checks only synthetic interface state; it is not a real login, tenant authorization test, API integration test, or hosted Preview.

Draft PR: [#5](https://github.com/Simplkz/SIMA/pull/5), branch `codex/sima-cp009-web-shell-20261105`. No merge, main update, staging, production, or public deployment.
## CP-010 contract review

Branch `codex/sima-cp010-catalog-contract-20261105` is a review-only contract stage on top of CP-009. Product identity, tenant boundaries and historical snapshot defaults already approved in CP-005 are carried forward; only the remaining catalog-specific choices are presented for owner confirmation. No schema or API implementation should begin before confirmation. Full G0 remains NOT PASSED; no real data, staging, production or deployment.