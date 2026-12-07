# SIM — продуктовый план и исторический реестр

> **Текущая марка (решение владельца, 2026-11-07): SIM — Smart Integrated Management.** Старые `SIMA`-названия этапов и документов сохранены для прослеживаемости; история и legacy-решения не удалялись. M0 не подтвердил файлы, безопасные к удалению. Full G0: **NOT PASSED**.

## CP-002/CP-003 — размещение и evidence gate (2026-12-04)

- [x] Зафиксировать подтверждённый владельцем предварительный инженерный KZ-only baseline.
- [x] Сравнить собственное серверное помещение в РК и KZ-дата-центр/облако по БД, резервным копиям, файлам, логам, мониторингу и Auth: [сравнение и перечень доказательств](../docs/compliance/CP-003-HOSTING-OPTIONS-KZ-2026-12-04.md); подготовить [форму сбора предложений](../docs/compliance/CP-003-PROVIDER-OFFER-WORKSHEET-2026-12-04.md).
- [ ] Назначить квалифицированного юриста РК и получить датированное заключение о локализации, трансграничной обработке, поддержке, обработчиках, Auth/OIDC и retention.
- [ ] Получить сопоставимые предложения и подтверждения регионов каждого слоя, subprocessors, DPA, SLA, стоимости и backup/DR.
- [ ] Утвердить целевые RPO/RTO и выполнить изолированную synthetic-only restore rehearsal с измерениями.
- [ ] Рассмотреть Auth/ZITADEL после CP-002/CP-003; пока не подключать hosted ZITADEL в ЕС.
- [ ] Сохранить **Full G0 = NOT PASSED** и **M2 Runtime = BLOCKED** до проверки требуемых доказательств.

## CP-009 — RU/KK синхронизация между вкладками (2026-12-06)

- [x] Сохранять локальный выбор языка и синхронизировать entry/workspace в других вкладках того же origin через `storage` event.
- [x] При удалении/сбросе предпочтения возвращаться к русскому и сообщать о синхронизации на активном языке.
- [ ] Добавить синтетическую проверку двух вкладок для переключения, удаления предпочтения и очистки listener при unmount.
- [ ] Запустить TypeScript и браузерные проверки на этой реализации; отдельно фиксировать результат production build из-за переменного Windows `EPERM`.


## CP-009 follow-up — ZITADEL OIDC browser flow

| Deliverable | Status | Evidence / open gate |
|---|---|---|
| Authorization Code + PKCE S256 and opaque SIM session | Implemented in draft PR #59, branch `codex/sim-zitadel-oidc-20261109` | Existing membership/RLS remains authoritative; no schema, role, permission or CP-007 write change |
| Owner callback routing | Synthetic code fix at SHA `a2f1770a321ab20ceb069877850f3c3e60e13da5` | Exact Next rewrite `/api/auth/callback/zitadel` → FastAPI `/v1/auth/callback`; state cookies scoped to registered path; synthetic tests added |
| Owner-supplied non-secret settings | Provided 2026-11-09; not verified in console | Issuer `https://simplkz.eu1.zitadel.cloud`, Client ID `398843507055387737`, redirect `http://127.0.0.1:4173/api/auth/callback/zitadel`, post-logout `http://127.0.0.1:4173/`, API `http://127.0.0.1:8000` |
| Runtime reachability | Blocked/unverified | Discovery URL returned HTTP 404; local API and web ports refused connections from this execution environment; no login attempted |
| Exact-SHA Actions | Not executed beyond job provisioning | On code SHA `a2f1770a321ab20ceb069877850f3c3e60e13da5`, API [42615238662](https://github.com/Simplkz/SIM/actions/runs/42615238662) and Web [42615238360](https://github.com/Simplkz/SIM/actions/runs/42615238360) failed before steps; one retry each identical; `steps: []`, logs `404 BlobNotFound`; no tests/typecheck/Playwright/build claimed |
| Protected runtime variables | Open | Generate `SESSION_SECRET` locally; keep client secret only in protected runtime if app is confidential. Never commit/paste secrets |
| CP-002/CP-003 regional/legal/infrastructure review | Open | Hosted Free region suitability and data processing require qualified review before real identities |
| Full G0 / M2 Runtime | NOT PASSED / BLOCKED | OIDC implementation does not close these gates |

No hosted ZITADEL test, Preview, staging, production, real account, real data, or 1C connection has occurred.

## CP-009 local UI follow-up — RU/KK public entry (2026-11-10)

Local-only branch `codex/sim-cp009-entry-bilingual-20261110`, based on checkout HEAD `fcb58d57b96903697886d05e68415e29f499559d`. The public entry screen now has RU/KK copy and an accessible locale switcher; preference key `sim.locale` is shared with the workspace and invalid/unavailable storage falls back to Russian. This changes no OIDC/API/auth behavior. The branch has no new commit and was not pushed; the local checkout remains ahead 1 / behind 3 relative to its existing origin refs, which were not fetched.

Local checks on the working tree: TypeScript **PASS**. The prior focused entry suite was **3/3 PASS**. The owner completed the full Playwright run from ordinary Windows PowerShell using `npm.cmd` and `PLAYWRIGHT_BROWSERS_PATH=0`: **33 passed, 3 skipped (36 total), 59.4 s**, normal runner exit. The three skips are FastAPI loopback tests gated by `SIMA_LOOPBACK_API_E2E`; Next Fast Refresh emitted a non-failing full-reload warning. This supersedes prior sandbox runs that hung during WebServer teardown. The latest standard `npm run build` **PASS** on Next.js 15.5.28 after a prior transient `EPERM`; no config workaround was added. ACL and direct directory creation did not show a persistent write denial, but the exact EPERM trigger remains undetermined. `apps/web/tests/cp009-web.spec.ts` contained a pre-existing local change and was not edited here, though included in the full run. No `.env`, hosted OIDC, 1C, GitHub Actions, push, or deployment. Full G0 **NOT PASSED**; M2 Runtime **BLOCKED**.

**Latest responsive/accessibility follow-up:** the 320 px Kazakh entry title previously overflowed its 282 px text column (317 px scroll width); a narrow-screen font-size adjustment now passes the no-horizontal-scroll test. The entry footnote contrast is checked at the WCAG AA normal-text threshold (4.5:1); existing reduced-motion behavior is asserted at 0.01 ms with one animation iteration. Full Playwright on the current working tree: **36 passed, 3 skipped of 39**, exit code 0 (1.4 min); all three skips are synthetic FastAPI loopback cases gated by `SIMA_LOOPBACK_API_E2E`. TypeScript **PASS**. Standard `npm run build` failed with Windows `EPERM` while creating `.next/server/app/workspace`; production build passed using a temporary alternate local `distDir` and temporary `next.config.ts` setting, which was then removed. The ignored output folder `.next-local-check-entry-20261110` remains because sandbox policy rejected cleanup (approval required, unavailable). No `.env` or secrets; no OIDC/1C connection, commit, push, or deployment. The pre-existing diff in `apps/web/tests/cp009-web.spec.ts` remains unchanged and was included in the full suite. Full G0 **NOT PASSED**; M2 Runtime **BLOCKED**.

**Follow-up diagnosis of Windows `EPERM` (2026-11-10):** standard `npm run build` initially reproduced failures at `.next/server/app/workspace` and `.next/static/chunks/app/workspace`. No Node processes or 4173/4174 listeners were present before diagnosis; no colliding target file or persistent ACL denial was found, and a direct Node `fs.mkdir` probe succeeded. The Defender event log was inaccessible. Temporarily disabling `webpackBuildWorker` passed once but failed on repeat, so the experiment was reverted and no code/config fix was retained. TypeScript **PASS** with the original config. A later standard `npm run build` on the original config and default `.next` completed **PASS** (Next.js 15.5.28, all build phases, exit code 0). The error was intermittent; its exact trigger is unconfirmed. No permanent distDir or worker workaround is configured.

**Final local review (2026-12-04):** the owner-provided full Playwright summary is **39 passed (1.1 min)** with the synthetic FastAPI loopback checks enabled; the captured output contains no exit code. `git diff --check` and `npm.cmd run typecheck` **PASS**. Standard production build was attempted twice with Next stopped; both runs failed at `EPERM: mkdir apps/web/.next/server/app/workspace`. Current-user ACL shows Full Control and the target directory appears after the failed build; the cause remains unconfirmed. No build configuration workaround, `.env`, auth/1C change, commit, push, or deploy was made. The user diff in `cp009-web.spec.ts` remains intact. Full G0 **NOT PASSED**; M2 Runtime **BLOCKED**.


## M0 inventory update — 2026-11-07

| Deliverable | Status | Evidence / open gate |
|---|---|---|
| Immutable CostPilot/SIMA GitHub snapshots, path compare, file counts | Done | CostPilot main 65 vs legacy branch 173; 34 ahead/0 behind, 108 added/27 modified. SIMA PR #15 pre-update tree 97 files; current M0 branch derives from unmerged #14 |
| Routes/API, SQL migrations/tables/RLS, formula/fixtures, direct dependencies, tests and docs inventory | Done on tracked GitHub snapshots | See [M0 audit §10](../docs/decisions/SIMA-3.0-M0-AUDIT-2026-11-06.md#10-расширенный-реестр-costpilot--sima-30-github-only-2026-11-07); local copies and database contents are explicitly uninspected |
| Component decisions (retain/adapt/replace/defer) | Done | Per-module registry in §10; no confirmed deletion candidates |
| File-by-file cleanup plan with proven replacement, closed dependencies, passing parity/security checks and recovery | Open | No path meets all prerequisites. No deletion has occurred; separate owner confirmation needed after future evidence |
| CI evidence on exact snapshots | Done with failures recorded honestly | SIMA #15 inventory commit 67b8d81 Web run 42279833489 PASS (TS, Playwright 4/4, build); parent #14 API 42262769562 PASS 117/117. API was not rerun for docs-only M0. CostPilot branch exact head run 42005121843 FAIL (E2E 8 pass/11 fail; build skipped) |
| Full M0 exit / G0 | Open | Independent review, migration/parity plan, CP-001 specialist review, CP-002 legal/tax, CP-003/DR evidence still open; full G0 NOT PASSED |

**Текущий baseline:** Master TZ v1.0 (первоначальное название документа — SIMA 3.0) принят владельцем 2026-11-06; текущее имя продукта — SIM. Новый roadmap M0–M7; M0 audit остаётся открытым, M1 synthetic Contract Foundation начат в отдельной GitHub feature-ветке. Полный G0 **NOT PASSED**; допускается только работа на synthetic data в GitHub feature branches. См. [ADR 0002](../docs/adr/0002-sima-3.0-roadmap-supersession.md) и [M0 audit](../docs/decisions/SIMA-3.0-M0-AUDIT-2026-11-06.md).

Ниже прежний CP ledger сохранён как историческая база реализации и CI evidence. Он не означает, что CP-фазы остаются целевым порядком SIM 3.0 и не разрешает автоматическое слияние веток.

## M1 Contract Foundation — M1-2 clean ERP contract core

Owner-approved synthetic baseline and logical contract: `docs/domain/M1-1C-READ-CONTRACT-PROPOSAL.md`. Current draft PR [#16](https://github.com/Simplkz/SIM/pull/16), branch `codex/sima-3.0-m1-2-erp-contract-core-20261107`, starts at M1 head `f04dff6134cff1b98f4285bb0632228b621358f8). Exact tested source head: `86abedbc03c5f4e069d4b231fd985c1eaf1f732a`.

M1-2 adds pure runtime normalization for product, warehouse, inventory balance, sale line and return line. `apps/api/tests/fixtures/erp_read_contract.v1.json` is the executable synthetic oracle; tests call runtime functions. Coverage: trusted tenant/source context; explicit legal-entity, product, warehouse and linked-sale mappings; opaque revisions with no ordering/current selection; unknown freshness; exact Decimal strings; three separate nullable stock measures; status-gated sales; distinct returns; unknown unit/status and content-free errors.

- API [run 42295291474: PASS](https://github.com/Simplkz/SIM/actions/runs/42295291474): lock/sync/export, loopback-only Compose, ephemeral PostgreSQL migration upgrade → downgrade → upgrade, readiness, **151/151 total tests**, including **34 M1-2 tests**.
- Web [run 42295291385: PASS](https://github.com/Simplkz/SIM/actions/runs/42295291385): TypeScript, Playwright **4/4**, production build.
- Both were triggered for PR #16 source head `86abedbc03c5f4e069d4b231fd985c1eaf1f732a`. The first API candidate [42294973733](https://github.com/Simplkz/SIM/actions/runs/42294973733) failed one test assertion for missing revisions; that test was corrected to use explicit revision tokens and final API passed.

No 1C adapter, API route, auth integration, DB/migration/RLS, permission, dependency, persistence, synchronization, outbox, real data or finance/stock formula was added. The module assumes caller authorization and does not test membership/RLS. Full G0 remains NOT PASSED.

### Before M2 — adapter gates

Confirm the Kazakhstan 1C:УТ release/build and technical owner; source objects, statuses and balance register; identity/legal-entity/warehouse/product mappings; revision/cursor/tombstone rules; freshness/clock-skew thresholds; CP-002 legal/retention/region decisions; CP-003 hosting, backup/restore and RPO/RTO.

## M2 — readiness worksheet (adapter not started)

The GitHub-only feature branch `codex/sima-3.0-m2-1c-readiness-20261107` adds [M2-1C-ADAPTER-READINESS.md](../docs/domain/M2-1C-ADAPTER-READINESS.md), an evidence checklist and unfilled mapping worksheet. It covers exact source version/interface; five source-object mappings; tenant/legal-entity/product/warehouse/sale links; status and unit semantics; revision/cursor/tombstone; snapshot completeness; freshness; CP-002 data/legal review; CP-003 infrastructure/recovery.

This is **preparation only**. No implementation of a source adapter, connection, credentials, upload, API, persistence or synchronization. Unknowns are not assumed. M2 entry criteria remain open; real records and pilot remain blocked, Full G0 NOT PASSED. Draft PR and Web CI result will be added after check completion.

## Исторический CP ledger

| ID | Тема | Статус | Блокер/результат |
|---|---|---|---|
| CP-001 | Паспорт R1 и контрольные кейсы | Арифметический baseline v1.0.0 закреплён; экспертная проверка открыта | KZ-01/EA-01/IM-01 сведены к одной синтетической версии; API run 42232704907 прошёл 79/79 tests и web run 42232704962 прошёл TS/Playwright 4/4/build; налоговая/бухгалтерская интерпретация и подпись специалиста не подтверждены. Три метрики утверждены, но baseline/targets и field-level version/override остаются открыты. См. docs/decisions/CP-001-SYNTHETIC-CONTROL-CASES-2026-11-06.md и G0 evidence register. |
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
| CP-011 | Поставщики и предложения | Synthetic read-only API + веб-интеграция реализованы; CI PASS | Draft PR #7/#8/#9 stacked. Code `25b01606329ff3af867561a5f61ef7213759d1d9`; Web run 42227899062: TS, Playwright 4/4, Next build; API run 42227898735: 75/75, migration cycle, lock/export, loopback Compose. Tenant/legal-entity read scopes verified; writes stay denied. OIDC/Preview, CP-002, CP-012 parser and full G0 remain open |
| CP-012–020 | Импорт, расчёты и закупки | CP-012: CSV и read-only XLSX slices прошли GitHub CI; эксплуатационная политика файлов открыта | CSV #13: 95/95 синтетических тестов; XLSX #14: 117/117 API tests (22 XLSX), lock/export, loopback Compose и миграционный цикл; web regression: TS, Playwright 4/4, build. 100k строк — цель stress-теста, не production-лимит. Hosted files ждут CP-002/CP-003. Детали и замеры — в implementation status и CP-012 decision doc. |
| CP-021–025 | Эксплуатация и платный пилот | Не подтверждено | Коммерческие, юридические, backup/restore, безопасность и пилотная приёмка |
| CP-026–030 | Запасы, продажи, интеграции, аналитика | Не реализовано | Нужны источники данных, методы, tenant/legal boundaries и интеграционные решения |
| CP-031–033 | AI и автоматизация | Отложено | Не запускать без отдельной политики данных, риска, лимитов и ручного контроля |

## CP-009 web acceptance details

[GitHub Actions run 42072296247](https://github.com/Simplkz/SIM/actions/runs/42072296247) passed on web code commit `68ad70df879746ab44c075758df01d7ee7afabb5`: TypeScript, 4/4 Playwright browser contracts, and Next.js production build. The browser run checks only synthetic interface state; it is not a real login, tenant authorization test, API integration test, or hosted Preview.

Draft PR: [#5](https://github.com/Simplkz/SIM/pull/5), branch `codex/sima-cp009-web-shell-20261105`. No merge, main update, staging, production, or public deployment.
## CP-010 implementation status

Owner confirmed the catalog recommendations on 2026-11-05. Branch `codex/sima-cp010-catalog-contract-20261105`, draft [PR #6](https://github.com/Simplkz/SIM/pull/6), is synthetic-only and remains unmerged.

API [run 42084751141](https://github.com/Simplkz/SIM/actions/runs/42084751141) passed pinned lock/export checks, loopback-only Compose, ephemeral PostgreSQL, migration upgrade/downgrade/re-upgrade, readiness and **60/60 unit/API/SQL tests**. Web [run 42084751170](https://github.com/Simplkz/SIM/actions/runs/42084751170) passed TypeScript, Playwright 4/4 and production build for the CP-009 shell. No hosted Preview is implied.

Products and categories have append-only revisions/audit; tenant membership and RLS are tested. Owner confirmed the strict CP-007 read-only matrix on 2026-11-05: verified members read only their tenant catalog; writes remain denied for everyone, and no roles are added. The package/attribute revision design is documented in `docs/domain/CP-007-CATALOG-PERMISSIONS-AND-REVISION-DESIGN.md`; grants, packaging archive, attribute schema evolution, CRUD/UI and imports remain future work. Local Windows tests were not run. Full G0 remains NOT PASSED; no real data, staging or production.

## CP-011 — read-only API и веб-интеграция (synthetic-only)

Кодовая ветка `codex/sima-cp011-web-readonly-20261106`, draft [PR #9](https://github.com/Simplkz/SIM/pull/9) поверх draft PR #8. Code head `25b01606329ff3af867561a5f61ef7213759d1d9`.

- UI использует серверную сессию для выбора tenant, затем tenant-context и scoped legal-entity/API calls. Без сессии не показывает организации/записи. Каталог, карточки поставщиков и offer versions — read-only; записи и идентификаторы закрыты.
- Смена tenant очищает текущие результаты, запросы и legal-entity/supplier selection. Ответы API проверяются по tenant ID; supplier price/currency остаются в исходном виде.
- Синтетические Playwright fixtures проверяют 401, выбор организации и юридического лица, каталог, предложение, пустые состояния, поиск/очистку, reset при переключении, клавиатуру и mobile 390px без горизонтального overflow.
- API/RLS tests проверяют scoped legal entities, скрытие unscoped entity в tenant и cross-tenant отказ. Это GitHub-hosted synthetic verification, не hosted Preview или авторизованная browser-проверка.
- Web [run 42227899062: PASS](https://github.com/Simplkz/SIM/actions/runs/42227899062): TypeScript, Playwright **4/4**, Next.js 15.5.28 production build.
- API [run 42227898735: PASS](https://github.com/Simplkz/SIM/actions/runs/42227898735): lock/export, loopback-only Compose, PostgreSQL, migration upgrade/downgrade/re-upgrade, **75/75 unit/API/SQL tests**.
- Веб rewrite требует optional `SIMA_API_ORIGIN`; production допускает только HTTPS. OIDC provider и deployed env не настроены. Локальные проверки не выполнялись.
- Не реализованы CRUD, идентификаторы, импортер, конвертация, сравнение и закупочные функции. CP-002/003 открыты; CP-012 parser/операционная политика не завершены; полный G0 **NOT PASSED**.

Review/merge: PR #6/#7/#8 остаются draft; GitHub показывал clean mergeable state, formal reviews и inline comments нет. Рекомендация — пока не сливать. После человеческого review и отдельного одобрения владельца — **#5 → #6 → #7 → #8 → #9**, обновляя/перебазируя дочерние PR и повторяя CI. Слияний нет.

## CP-012a1 — CSV parser slice

In review on `codex/sima-cp012-csv-parser-20261106`: bounded in-memory CSV parsing with explicit caller-provided resource limits and synthetic unit cases. No upload, persistence, domain import, XLSX parser, or operational storage policy is included. On code head `b525da5b172cec71a9f5af6124cfef077c41bc8d`, API run [42249905214: PASS](https://github.com/Simplkz/SIM/actions/runs/42249905214): lock/export, loopback Compose, migration cycle and 95/95 synthetic tests (including 16 CSV parser tests). Web run [42249905353: PASS](https://github.com/Simplkz/SIM/actions/runs/42249905353): TypeScript, Playwright 4/4 and production build. These are GitHub-hosted checks; CP-002/CP-003 and full G0 remain open.


## CP-012a2 — XLSX parser status (synthetic-only; GitHub CI PASS)

Branch codex/sima-cp012-xlsx-parser-20261106 is a separate draft stacked on codex/sima-cp012-csv-parser-20261106. No branches were merged. The code adds required caller-supplied resource limits, ZIP CRC/structure checks before handing content to openpyxl, secure XML preflight, explicit visible-sheet selection, and read-only row iteration with formula cells nulled. Synthetic unit cases cover shared-string count limits, invalid indexes rejected before openpyxl, and a 100,000-data-row timing/memory measurement. On parser-fix commit `11a0749deb355b6e5001185a6bf82ded1580f4f9`, GitHub-hosted API [run 42262102868: PASS](https://github.com/Simplkz/SIM/actions/runs/42262102868) verified `uv lock --check`, locked sync and hash-pinned export with no diff, loopback-only Compose, ephemeral PostgreSQL migration upgrade/downgrade/re-upgrade, readiness, and **117/117 synthetic unit/API/SQL tests**, including 22 XLSX parser tests. Its stress line was `rows=100001 archive_bytes=1242334 elapsed_ms=27537.8 peak_traced_bytes=14475068`; 100,001 includes the header plus 100,000 synthetic data rows. This is a GitHub-hosted measurement, not a production limit. Web [run 42262102953: PASS](https://github.com/Simplkz/SIM/actions/runs/42262102953) passed TypeScript, existing-shell Playwright 4/4, and the Next.js production build; it is not a browser-based workbook test. Earlier candidate runs 42256121020 (test fixtures) and 42257045461 (duplicate lock entry) failed and were corrected; these final successful runs supersede them. No local Windows run was performed. No network upload, storage, real files, staging, production or Preview.


## SIM 3.0 roadmap — текущий план

| Фаза | Цель | Статус на 2026-11-06 |
|---|---|---|
| M0 Freeze & Audit | Снимок, inventory модулей/формул/тестов/миграций, transition ADR | В работе на `codex/sima-3.0-m0-audit-20261106`; первичная API/migration/test inventory записана; dependency/rollback review остаётся открытым; Web CI 42272874303 прошёл TypeScript/Playwright 4/4/build; API workflow не запускался из-за документационного diff |
| M1 Contract Foundation | Canonical source ownership, clean read-only ERP contract core and synthetic fixtures | M1-1 approved; M1-2 pure runtime normalizers implemented. On tested head `86abedbc03c5f4e069d4b231fd985c1eaf1f732a`, API run 42295291474 passed 151/151 (34 M1-2); Web run 42295291385 passed TypeScript, Playwright 4/4, build. No 1C adapter/API integration. M2 gates remain: 1C release/source mapping/version/freshness plus CP-002/003 |
| M2 1C Connector | Поддерживаемый 1С:УТ KZ read-only adapter, sync, freshness, reconciliation | Adapter NOT STARTED. Readiness worksheet создана. Web run 42352382871 прошёл TypeScript/Playwright 4/4/build; это docs-only CI. Версия/интерфейс 1С, техвладелец, mappings, тестовая среда и CP-002/003/G0 открыты |
| M3 Dashboard | Фактические KPI с источниками, периодом, качеством и drill-down | Не начат; фактических источников ещё нет |
| M4 Decision Engine | Объяснимые детерминированные сигналы и закупочные черновики | Не начат; finance sign-off обязателен |
| M5 Cash/Scenario | Ограничения бюджета и what-if сценарии | Отложен после подтверждения ценности |
| M6 SIM Ask | Allowlisted tool gateway, без самостоятельной арифметики/действий | Не начат; необязательный этап |
| M7 Controlled Writeback | Ограниченная запись в 1С с отдельным gate | Отложен; отдельный ADR и интеграционный аудит обязательны |

**Guardrails:** не удалять legacy/CP модули до доказанной замены и rollback; не менять формулы без согласованных эталонов и экспертной проверки; не сливать PR #1–#14 автоматически; никаких реальных данных, hosted 1С, Preview, staging, production или клиентских файлов до закрытия соответствующих gates.


## M2 readiness follow-up — evidence gate (runtime not started)

### Recorded facts and proposed baseline

- [x] Record public edition/release checkpoints; this is not a complete patch/build history.
- [x] Keep UT KZ 3.4.5.21 and Accounting KZ 3.0.75.1 as proposed synthetic test targets only; neither is confirmed as an installed version.
- [x] Consider Accounting KZ as a separate read-only source; no native UT↔Accounting exchange is assumed.
- [x] Record REST/OData as a candidate for a future synthetic read test, not as proof that these installations expose particular objects or deny writes.
- [x] Record Simplkz as accountable integration owner and the owner's statement “1С-среда: владелец/администратор”; this does not prove a provisioned test base, credentials, or administrator qualification.

### Evidence required before M2 runtime work

- [ ] Confirm two isolated, empty synthetic infobases or record that they are not provisioned. Provide sanitized region/deployment, license/access status, isolation and reset/cleanup ownership; keep secrets out of GitHub and chat.
- [ ] Provide exact installed UT KZ and Accounting KZ configuration release/build plus exact platform/runtime build for each; include date, localization, enabled modules and extensions/customizations. If unknown, keep **Unknown**.
- [ ] Confirm vendor compatibility for the actual configuration/platform pair; do not infer it from public example releases.
- [ ] Provide safe, version-specific REST/OData support evidence and a sanitized object/method allowlist for nomenclature, warehouses, balances, sales and returns.
- [ ] Provide sanitized least-privilege grants for both sources and synthetic evidence that reads succeed while create/update/delete are denied.
- [ ] Complete the five source-object/register mappings, including identity, legal-entity/product/warehouse/sale scopes, status/unit/revision/cursor/tombstone and snapshot-completeness semantics.
- [ ] Close required CP-002 and CP-003 evidence before any runtime data transfer.

No 1C adapter or exchange has been run. M2 runtime remains **NOT STARTED**; no real data, credentials, Preview, staging or production. Full G0 remains **NOT PASSED**.

Documentation update validation: Web GitHub Actions [run 42356063273: PASS](https://github.com/Simplkz/SIM/actions/runs/42356063273), on exact head `7dd04648ffa7de68645c30074395282e6039b562`; TypeScript, browser acceptance and production build passed. After the final checklist gate wording update, CI was triggered again; report its final result separately. API workflow is not expected for documentation-only changes.


## M1-3 — проверка изоляции идентичности источников

Добавлен синтетический тест для одинакового внешнего ID, кода и opaque revision при двух доверенных source-instance contexts. Разные source-instance и явные legal-entity mappings должны давать разные scope и idempotency keys. Это защита от ошибочного слияния записей из УТ и Бухгалтерии по совпавшим значениям, а не проверка или реализация адаптера.

- [x] Контракт-тест добавлен в существующий runtime test module; отдельные фикстуры остаются синтетическими.
- [ ] Проверить API и Web GitHub Actions на итоговом SHA и записать точные результаты.
- [ ] Открыть draft PR поверх M2 readiness branch; не сливать.
- [ ] Не менять main, permissions, schema, formulas, staging, production или Preview.

Full G0 остаётся **NOT PASSED**. Реальная 1С, подключение, авторизация, persistence и межсистемное сопоставление не проверялись.


M1-3 GitHub verification completed for source head `462f22eb9c78d2425fc6fce1aeca05f41cee6508` on draft PR [#18](https://github.com/Simplkz/SIM/pull/18): API [run 42358201959: PASS](https://github.com/Simplkz/SIM/actions/runs/42358201959), **152/152** synthetic tests including 35 M1 contract tests; Web [run 42358201870: PASS](https://github.com/Simplkz/SIM/actions/runs/42358201870), TypeScript, Playwright **4/4**, production build. The test-only stage is complete. PR remains unmerged; no real 1C, Preview, staging, production, or main changes. Full G0 remains NOT PASSED.


## M1-4 — explicit source mapping contract

- [x] Add a pure, in-memory manual link model for one product record from each of two distinct trusted source instances.
- [x] Preserve both source IDs, opaque revisions, and source/legal-entity scopes; do not match records by business identifiers.
- [x] Require explicit tenant agreement and trusted legal-entity aliases resolving both records to the same canonical scope.
- [x] Model correction as an append-only revoke event and retain prior mapping/source revision evidence.
- [x] Add synthetic tests for conflicts, tenant/entity boundaries, duplicate/replayed IDs, and revocation/correction.
- [ ] Record API/Web GitHub Actions results for the final branch SHA.
- [ ] Keep PR draft/unmerged; do not change main, schema, API, permissions, actual 1C, Preview, staging or production.

Open before any persisted mapping: authorize actors and review/approval rule; define transaction/concurrency guarantee; identify how canonical products are created and retired; set audit retention under CP-002. Full G0 remains NOT PASSED.


M1-4 checks completed on source commit `71e3b0b92ff4b82dc25779908b2823d449feda2c`: API [run 42360183989: PASS](https://github.com/Simplkz/SIM/actions/runs/42360183989), **166/166** synthetic tests and migration/lock checks; Web [run 42360183983: PASS](https://github.com/Simplkz/SIM/actions/runs/42360183983), TypeScript, Playwright **4/4**, production build. Draft PR [#19](https://github.com/Simplkz/SIM/pull/19) remains open and unmerged. No local, real 1C, Preview, staging or production test. Full G0 remains NOT PASSED.


## M1-5 — repeated and competing mapping decisions

- [x] Validate active source identity uniqueness during history replay, not only while creating a link against current history.
- [x] Add synthetic tests for conflicts at either endpoint and candidates independently created from the same stale history.
- [x] Verify revocation preserves previous events/revisions and competing remaps from revoked history fail when combined.
- [ ] Record final branch SHA and GitHub Actions results.
- [ ] Keep implementation pure/in-memory; no DB, API, authorization, adapter or real 1C.

Future persistence still needs a separately reviewed atomic uniqueness and transaction design. Full G0 remains NOT PASSED.


M1-5 source head `93722abdf34dcb3a22bea3d40e69b6186797010b`: API [run 42360864986: PASS](https://github.com/Simplkz/SIM/actions/runs/42360864986), 169/169 tests; Web [run 42360865016: PASS](https://github.com/Simplkz/SIM/actions/runs/42360865016), TypeScript, Playwright 4/4, production build. M1-4 Web run [42360391238: PASS](https://github.com/Simplkz/SIM/actions/runs/42360391238) completed for SHA `02a4c0d0ff9dffc9d66933ca01d50c28aaf5025f`. PR #20 remains draft and unmerged; Full G0 remains NOT PASSED.


## M1-6 — mapping confirmation design

- [x] Specify preview contents and explicit human confirmation for creation.
- [x] Specify controlled reason + explicit mapping-specific confirmation for revocation.
- [x] Specify trusted actor and server timestamp; client-supplied actor/time are not trusted.
- [x] Specify retry safety, stale-preview rejection, endpoint uniqueness and atomic concurrency checks as future requirements.
- [ ] Decide who may create/revoke under a future CP-007 write matrix; current access remains read-only.
- [ ] Decide single-person vs second-person approval.
- [ ] Approve canonical product/legal-entity mapping governance and audit reason/retention under CP-002.
- [ ] Define persistence transaction/version strategy before any schema/API implementation.

M1-6 is design-only: no tests or executable changes, no roles/auth/API/database/migrations or 1C connection. Full G0 remains NOT PASSED.


## M1-7 — confirmation contract and G0 owner packet

- [x] Add pure preview/confirmation validation contracts and synthetic cases; no state is applied.
- [x] Cover stale preview/history, identical retry, changed-content command reuse, forbidden client actor/time, trusted attribution separation, active mapping conflicts and competing previews.
- [x] Prepare decision options/consequences/evidence for CP-007, dual control, entity mappings, CP-002 audit retention, 1C synthetic environment and remaining G0 evidence.
- [ ] Record exact GitHub Actions results for final SHA.
- [ ] Keep CP-007 read-only; do not add roles, authorization, API, persistence, schema, migrations, 1C connection or real data.

Decision packet: docs/decisions/SIMA-3.0-G0-MAPPING-OWNER-DECISION-PACKET-2026-11-07.md. Full G0 remains NOT PASSED.


M1-7 verified on source head `9503ed445891f456c299a5717a1dc898ded494cb`: API [42373811476: PASS](https://github.com/Simplkz/SIM/actions/runs/42373811476), 177/177 synthetic tests; Web [42373811459: PASS](https://github.com/Simplkz/SIM/actions/runs/42373811459), TypeScript, Playwright 4/4, production build. First API attempt 42373658250 found a test-helper SyntaxError caused by a literal backslash-n; fixed before the passing run. Tests are GitHub-hosted only. No live 1C or persistence. Full G0 remains NOT PASSED.


## M2 adapter proposal — 2026-11-07

Proposal and synthetic contract-test matrix: [M2 adapter implementation plan](../docs/domain/M2-ADAPTER-IMPLEMENTATION-PLAN.md). M2 runtime remains NOT STARTED because the evidence gate is open. Installed platform/configuration builds, synthetic base provisioning, version-specific REST/OData object allowlists and verified read-only grants remain unconfirmed. CP-002 and CP-003 also remain open. No worksheet facts were added in this update; no 1C connection, credentials, runtime adapter or real data. Full G0 remains NOT PASSED.


## M2 Synthetic Integration Core — runtime adapter remains blocked

The feature branch adds a local in-memory simulator and synthetic-only full/delta synchronization core using the approved M1 contract. The authenticated dashboard/sync endpoints are opt-in and restricted to development/test; they never call 1C or persist state. Missing rows are surfaced but never deleted; opaque revisions are not ordered and freshness remains Unknown. See [M2 Evidence Checklist](../docs/domain/M2-EVIDENCE-CHECKLIST.md) and [implementation plan](../docs/domain/M2-ADAPTER-IMPLEMENTATION-PLAN.md).

Verified code/test SHA `5e5a6f40d459d4a1029a35714bb9fc2efc99dd90`: [API run 42396756557: PASS](https://github.com/Simplkz/SIM/actions/runs/42396756557) PASS (lock/export, loopback Compose/PostgreSQL, Alembic cycle, **200/200 Python tests**); [Web run 42396756495: PASS](https://github.com/Simplkz/SIM/actions/runs/42396756495) PASS (TypeScript, Playwright **4/4**, production build). These are synthetic CI results only.

M2 runtime adapter entry remains blocked: exact installed 1C builds, two isolated synthetic bases, version-specific object/method allowlists, tested read-only grants, CP-002 and CP-003 evidence are absent. No credentials, real records, hosted services, migrations, schema changes, or deployment. Full G0 remains NOT PASSED.


## M2 sync failure atomicity follow-up

- [x] Add synthetic tests proving a failed full sync after a successful baseline preserves existing records and checkpoint.
- [x] Add synthetic tests proving a later-page delta failure after earlier-page staging preserves records, checkpoint, and last-success time.
- [x] Record GitHub Actions results for code/test SHA `1f15450387de6ebda52622f366a08ede65420b97`.

In-memory synthetic tests only; no sync behavior, persistence, schema, permissions, CP-007, or 1C integration changed. M2 runtime remains blocked; Full G0 remains NOT PASSED.


Verification for code/test SHA `1f15450387de6ebda52622f366a08ede65420b97`: API [run 42402500327: PASS](https://github.com/Simplkz/SIM/actions/runs/42402500327), **203/203 Python tests**, lock/export, loopback-only Compose/PostgreSQL, Alembic cycle; Web [run 42402500459: PASS](https://github.com/Simplkz/SIM/actions/runs/42402500459), TypeScript, Playwright **4/4**, production build. Synthetic CI only; no live 1C verification. Full G0 remains NOT PASSED.


## M2 delta retry diagnostic consistency — synthetic-only

- [x] Internally review PR #26–#28; identify retry-count mismatch between full and delta failure handlers.
- [x] Report delta retry count as retries rather than total attempts.
- [x] Add synthetic failure-after-staging coverage for exhausted later-page retries, checkpoint/data/last-success preservation, and content-free diagnostic history.
- [x] Run GitHub Actions for the code/test SHA and record exact results.

No runtime adapter, new persistence, schema, role, permission, or CP-007 change. No real 1C. Full G0 remains NOT PASSED.


### M2 delta retry diagnostic — verification for code/test SHA `97808e01de1a7db67f8a5fd8b7a08f66f7219655`

- [x] Record API [run 42403640112: PASS](https://github.com/Simplkz/SIM/actions/runs/42403640112): lock/export, loopback-only Compose/PostgreSQL, Alembic cycle, **204/204 tests**.
- [x] Record Web [run 42403640037: PASS](https://github.com/Simplkz/SIM/actions/runs/42403640037): TypeScript, Playwright **4/4**, production build.

Synthetic CI only. No real 1C or user data. Full G0 remains NOT PASSED.


## M2 concurrent sync contract — synthetic-only

- [x] Add deterministic barrier-started tests for four parallel identical full-sync calls.
- [x] Add deterministic barrier-started tests for four parallel delta calls after a successful baseline.
- [x] Assert single insert/checkpoint advance, no duplicate versions, and retained per-call diagnostics.
- [ ] Record GitHub Actions results for the final branch head.

No sync behavior, API, database, schema, roles, permissions, CP-007, or 1C connection changed. Full G0 remains NOT PASSED.


- [x] Record API [run 42405429015: PASS](https://github.com/Simplkz/SIM/actions/runs/42405429015) for code/test SHA `f81154ad555ad9fa5f703c8274c528c362b04f31`: **206/206 tests**, lock/export, loopback-only Compose/PostgreSQL and Alembic cycle.
- [x] Record Web [run 42405429117: PASS](https://github.com/Simplkz/SIM/actions/runs/42405429117) for code/test SHA `f81154ad555ad9fa5f703c8274c528c362b04f31`: TypeScript, Playwright **4/4**, production build.
- [x] Confirm no sync implementation change was required; concurrency checks passed on the existing lock-protected in-memory engine.

These runs are synthetic GitHub CI only. CP-007 remains read-only, M2 runtime is blocked, and Full G0 remains **NOT PASSED**.


## M2 mixed full/delta concurrency contract and regression

- [x] Record the contract before implementation: lock-serialized operation order; delta reads the cursor inside its turn; successful state/checkpoint publication; replay of the same snapshot ID cannot rewind its advanced delta cursor; opaque cursors are never ordered; distinct snapshot IDs remain unresolved.
- [x] Add deterministic event-gated concurrent tests for both full→delta and delta→full orders.
- [x] Confirm the delta→full case fails on test SHA `8a2b1bbd3f6f7bd56f86a527dfe282082c3072f5`: API [run 42407620058](https://github.com/Simplkz/SIM/actions/runs/42407620058) ran 207 tests, one regression assertion failed because the same-snapshot replay rewound the cursor.
- [x] Apply the narrow fix for replay of the same snapshot ID and verify API [run 42407779096: PASS](https://github.com/Simplkz/SIM/actions/runs/42407779096) on code/test SHA `b6214efa09306d95b8ba44b9e76aa038c193bd47`: **207/207 tests**, lock/export, loopback-only Compose/PostgreSQL, Alembic cycle.
- [ ] Record final documentation-head GitHub Actions results from draft PR #31.

No cursor ordering is inferred across distinct snapshot IDs. Synthetic-only, no real 1C. CP-007 remains read-only and Full G0 remains NOT PASSED.


## M2 mixed sync failure/success tests

- [x] Record expected behavior before tests: failed full after staging leaves baseline intact before queued delta; failed delta after staging/retry exhaustion leaves baseline intact before queued same-snapshot full replay.
- [x] Force full-fail → delta-success and delta-fail → full-success order with simulator gates/events, not timing assumptions.
- [x] Check pre-success records, snapshot/cursor pair and last-success timestamp; check final cursor/versions and all run diagnostics.
- [x] Correct the test's expected content-free normalizer error code after API run [42409178906](https://github.com/Simplkz/SIM/actions/runs/42409178906) ran 209 tests with one assertion mismatch; the state-preservation cases themselves passed.
- [x] Verify code/test SHA `1e891f87873027c9a63cc0a2dd2e158adddb2b3c` via API [run 42409462271: PASS](https://github.com/Simplkz/SIM/actions/runs/42409462271): **209/209 tests**, lock/export, loopback Compose/PostgreSQL, Alembic cycle.
- [ ] Record API/Web Actions for final documentation head.

Only synthetic tests and contract/docs changed; no runtime behavior change. No real 1C, permission or CP-007 change. Full G0 remains NOT PASSED.


## M2 remaining mixed outcome combinations

- [x] Specify full success → delta failure and delta success → full failure before implementation/test changes.
- [x] Use event-gated deterministic execution and capture committed state before the queued operation fetches.
- [x] Verify records/revisions, checkpoint, last-success and all run diagnostics after each combination.
- [x] Record API [run 42411141065: PASS](https://github.com/Simplkz/SIM/actions/runs/42411141065) for code/test SHA `184bd9b36ff79cc8863b93cbe005aed8e9dc44b2`: **211/211 tests**, lock/export, loopback-only Compose/PostgreSQL, Alembic cycle.
- [ ] Record API/Web Actions for final documentation head.

Only synthetic tests/docs changed; implementation behavior is unchanged. No real 1C, no CP-007 changes. Full G0 remains NOT PASSED.


## M2 concurrent tenant isolation

- [x] Specify before testing that two tenant contexts resolve to separate engine/simulator state and own records, checkpoint, last-success and diagnostics.
- [x] Synchronize tenant A and B scenarios through a shared deterministic barrier while exercising mixed full/delta calls.
- [x] Verify tenant tags, independent record counts/revisions, cursor 001 vs 002, last-success and local run histories.
- [x] Correct test expectations after [run 42412625622](https://github.com/Simplkz/SIM/actions/runs/42412625622) showed a successful replay updates checkpoint timestamp, and [run 42412840336](https://github.com/Simplkz/SIM/actions/runs/42412840336) showed a successful full updates last-success.
- [x] API [run 42413123347: PASS](https://github.com/Simplkz/SIM/actions/runs/42413123347) for code/test SHA `bce39d975d8d127284cfce56fb809eaccf7d03a2`: **212/212 tests**, lock/export, loopback Compose/PostgreSQL, Alembic cycle.
- [ ] Record API/Web Actions for final documentation head.

No runtime, schema, permission or CP-007 change. Synthetic in-memory only; Full G0 remains NOT PASSED.


## M2 — одинаковые run ID между tenant

- [x] Описать допустимое совпадение run ID между разными engine до изменения теста.
- [x] Добавить детерминированную проверку tenant-specific run history/diagnostics при одинаковых ID.
- [x] API CI для code/test SHA `988053c8d55a7c72771865383786534c951e482a`: [run 42416832481 PASS](https://github.com/Simplkz/SIM/actions/runs/42416832481).
- [x] Проверить: реализационный дефект не подтверждён; поведение синхронизации не менялось.
- [x] API [run 42417009481: PASS](https://github.com/Simplkz/SIM/actions/runs/42417009481), 212/212; Web [run 42417009389: PASS](https://github.com/Simplkz/SIM/actions/runs/42417009389), TypeScript, Playwright 4/4 и production build на SHA `3ae2c5ba790502364f3a8a934fa7009f553f858e`.

Synthetic in-memory only. CP-007 остаётся read-only; без реальной 1С, схемы, ролей, permissions, main или deployment. Full G0 remains **NOT PASSED**.

Итоговые проверки после этой записи выполняются на точном HEAD ветки и записаны в PR #35.

## M2 — tenant-scoped diagnostic API summary

- [x] Specify behavior before tests for identical tenant-local run IDs and repeated synthetic source identities.
- [x] Add authenticated API test with separate per-tenant full/delta outcomes and dashboard history checks.
- [x] Confirm no implementation defect; no runtime behavior, CP-007, schema, roles or permissions changed.
- [x] API [run 42417783448: PASS](https://github.com/Simplkz/SIM/actions/runs/42417783448) on code/test SHA `e4cf08bb824f62f8053fbabc880aa7726f7b9f5e`: **213/213**, lock/export, loopback Compose/PostgreSQL, migration cycle.
- [x] Web workflow not triggered for this API/test/docs-only change; no web code changed.
- [x] API [run 42417991549: PASS](https://github.com/Simplkz/SIM/actions/runs/42417991549), 213/213; Web [run 42417991534: PASS](https://github.com/Simplkz/SIM/actions/runs/42417991534), TypeScript, Playwright 4/4, production build. Both checked documentation SHA `524d6079cd6d11baa3ce59eb603c2c596d8fc0ed`.

Synthetic-only; API test does not establish database/RLS isolation. Full G0 remains **NOT PASSED**.

После фиксации этой строки Actions повторно запускаются для нового точного HEAD ветки.

## M2 — fail-closed API при чужом tenant header

- [x] Проверить dashboard/sync с сессией одного tenant и заголовком другого в обе стороны.
- [x] Утвердить ожидаемый безопасный отказ `404 tenant_not_available` и отсутствие изменений всех двух состояний.
- [x] Сверить записи, checkpoint, last-success и run history до/после отказов.
- [x] API [run 42454647170: PASS](https://github.com/Simplkz/SIM/actions/runs/42454647170) на code/test SHA `24ebe9c3c3a7e3f30d87c8d4bef74fe35b455c42`: **214/214**, lock/export, loopback Compose/PostgreSQL, migration cycle.
- [x] Подтвердить, что исправление реализации не требуется; покрытие synthetic API/session boundary не трактуется как DB/RLS проверка.

CP-007 read-only; no 1C or real data; Full G0 remains **NOT PASSED**.

## M2 — отсутствие/неизвестная/неподходящая сессия

- [x] До тестов записан контракт отказа: нет cookie или неизвестный token → `401 authentication_required`; известная сессия без membership запрошенного tenant → `404 tenant_not_available`.
- [x] Для dashboard и sync проверены все три случая; для tenant mismatch проверены оба направления. Sync отправляет валидную синтетическую команду.
- [x] До отказов созданы разные synthetic histories двух tenant; проверено, что invalid requests не вызывают `registry.engine_for`, не создают engines и не меняют registry, records, checkpoint, last-success или diagnostics.
- [x] API code/test SHA `4aa69e8b7f2bc19446beb95ea8483673bfdbde37`: [run 42456058399: PASS](https://github.com/Simplkz/SIM/actions/runs/42456058399), **215/215 тестов**, lock/export, loopback-only Compose/PostgreSQL, Alembic cycle.
- [x] Документационный SHA `f94c5ae50fc7ea63c6c6983ac502e061c542baab`: API [run 42456293384: PASS](https://github.com/Simplkz/SIM/actions/runs/42456293384), 215/215; Web [run 42456293378: PASS](https://github.com/Simplkz/SIM/actions/runs/42456293378), TypeScript, Playwright 4/4 и production build. Повторные проверки итогового head после этой записи прикреплены к draft PR #38.

Это только synthetic FastAPI/session boundary и in-memory registry, не доказательство DB/RLS или production auth. CP-007 остаётся read-only; реальные 1С/данные, схема, роли, permissions, main, merge и deployment не менялись. Full G0 остаётся **NOT PASSED**.

## M2 — synthetic route gating and SessionStore absence

- [x] Записан контракт до тестов: flag off → обе ручки отсутствуют (404) во всех окружениях; staging/production остаются закрыты даже при прямом некорректном Settings с flag on.
- [x] Проверены dashboard и sync в development/test при включённом flag, но отсутствующем SessionStore: ожидается 503 `authentication_not_configured`.
- [x] Подменён `registry.engine_for`; запросы с отсутствующим SessionStore не обращаются к engine, карта движков остаётся пустой; для запрещённых конфигураций registry не создаётся.
- [x] Проверки Settings подтверждают запрет включения M2 flag и в staging, и в production.
- [x] API code/test SHA `a82488864e9065757916c6e556606a3a5d592b12`: [run 42457047026: PASS](https://github.com/Simplkz/SIM/actions/runs/42457047026), **216/216 тестов**, lock/export, loopback Compose/PostgreSQL, Alembic cycle.
- [x] Web workflow не запускался для API/config/test-only SHA; проверки итогового документационного SHA будут указаны в draft PR #39.

Runtime-код не менялся, дефект не подтверждён. Synthetic configuration/API tests не подтверждают production auth или deployment settings. CP-007 read-only, Full G0 — **NOT PASSED**; нет 1С, реальных данных, ролей, схемы, permissions, main, merge или deployment.

## M2 — fail-closed при ошибке SessionStore

- [x] До теста записано существующее поведение: `psycopg.OperationalError` не имеет специального HTTP-маппинга; FastAPI возвращает общий 500 `Internal Server Error` без исходного текста ошибки.
- [x] Синтетический SessionStore fake падает до выдачи tenant context; проверены dashboard и sync с валидными запросами.
- [x] Проверено, что `registry.engine_for` не вызывается и map движков остаётся пустой.
- [x] API code/test SHA `642640625d2638b4c336758bcdfda3c9dad5080f`: [run 42458688053: PASS](https://github.com/Simplkz/SIM/actions/runs/42458688053), **217/217 тестов**, lock/export, loopback Compose/PostgreSQL, Alembic cycle.
- [x] Документационный SHA `daaec05039a16944e7d4be56058667c7c30e2b45`: API [run 42458851926: PASS](https://github.com/Simplkz/SIM/actions/runs/42458851926), 217/217; Web [run 42458851917: PASS](https://github.com/Simplkz/SIM/actions/runs/42458851917), TypeScript, Playwright 4/4, production build. Повторные Actions итогового head указываются в draft PR #40.

Это синтетическая проверка fail-closed API boundary, не outage/recovery тест базы или production policy. Runtime-код не менялся; CP-007 read-only, Full G0 — **NOT PASSED**. Нет 1С, реальных данных, schema/roles/permissions, main, merge или deployment.


## M2 synthetic session transaction-exit failure guard

- [x] Define outcome before code changes: on existing `psycopg.OperationalError` during tenant transaction exit after yield, dashboard and sync return the current generic HTTP 500; no exception text leaks; no registry/engine access or sync state change.
- [x] Add synthetic exit-failing SessionStore test for both dashboard and full sync. Pre-fix test run [42459846557](https://github.com/Simplkz/SIM/actions/runs/42459846557) confirmed a defect: the only failure was the new assertion; engine access occurred and sync mutated in-memory state before the request surfaced 500. 218 tests ran.
- [x] Fix ordering: finish session transaction exit before calling `registry.engine_for`; preserve existing SessionNotFound/TenantNotFound mappings and allow the existing generic OperationalError 500.
- [x] Verify fixed code at SHA `98a22efdd6179aebff049c28c499c7a27392a62e`: API Actions [42459992649 PASS](https://github.com/Simplkz/SIM/actions/runs/42459992649), **218/218 tests**, 21.030 s; lock/export, loopback Compose/database migrations and synthetic contracts passed.
- [x] Verify the docs-updated head at `af923b03dbf6fb447ad0ccac642c9dfc79f5c87f`: API Actions [42460325140 PASS](https://github.com/Simplkz/SIM/actions/runs/42460325140), Web Actions [42460325004 PASS](https://github.com/Simplkz/SIM/actions/runs/42460325004); TypeScript, browser acceptance, production build, lock/export, loopback Compose/migration checks and 218 API tests passed.
- [ ] Keep PR #41 open/draft and the dependency chain #26–#41 unmerged until separate owner approval/review.
- [ ] Keep real 1C/runtime adapter, real data and Full G0 blocked.

CP-007 remains read-only. No roles, permissions, schema, migrations, external integration, Preview, staging or production changed; Full G0 remains **NOT PASSED**.


## M2 SessionStore failure-phase verification

- [x] Record expected outcomes before tests: entry `SessionNotFound` → 401, `TenantNotFound` → 404, existing `psycopg.OperationalError` → generic 500; body/exit operational errors → generic 500; no registry/engine access or mutation on any failed verification phase.
- [x] Reuse existing synthetic entry and transaction-exit tests; add body-consumption failure after yield using a fake context property that raises existing `psycopg.OperationalError`.
- [x] Confirm dashboard and valid full-sync both return generic 500 without exception text, call `engine_for` zero times, and leave the registry engine map empty. No runtime defect found; no runtime change made.
- [x] API Actions at test SHA `cc5d2800cc3007137e2fc6830e3924613e597c96`: [42461106394 PASS](https://github.com/Simplkz/SIM/actions/runs/42461106394), **219/219 tests** in 27.185 s; lock/export and loopback Compose/migration checks passed.
- [x] Verify API/Web Actions on docs-updated SHA `c4d79bab0d57ca5507466042cf57a33eb8bb86a7`: API [42461310939 PASS](https://github.com/Simplkz/SIM/actions/runs/42461310939), 219/219 tests in 20.616 s; Web [42461310937 PASS](https://github.com/Simplkz/SIM/actions/runs/42461310937), TypeScript, Playwright and production build.
- [ ] Keep PR #26–#42 open/draft and unmerged pending separate review/owner decision.

CP-007 remains read-only; Full G0 remains **NOT PASSED**.

## M2 — post-session engine failure atomicity (synthetic-only)

- [x] Record the expected HTTP/state contract before adding tests: acquisition/read failures use existing generic 500 behavior; handled sync failures retain a safe diagnostic and preserve committed state.
- [x] Test engine factory failure after a successfully exited session transaction: generic 500, no leaked detail, no engine cached.
- [x] Test dashboard read failure after existing runs: no fabricated run, prior diagnostics/records/checkpoint/last-success remain unchanged.
- [x] Test sync retry exhaustion before the first accepted page and after a delta page has staged: failed API summary/diagnostic retained, zero inserted records, committed records/checkpoint/last-success preserved.
- [x] Confirm no runtime defect; no runtime implementation change.
- [x] API Actions for code/test SHA `0fbc03c5d95aa172f8a827985bb3bc0edca7d53e`: [run 42462407236: PASS](https://github.com/Simplkz/SIM/actions/runs/42462407236), **222/222 tests** in 37.368 s; push run [42462403836: PASS](https://github.com/Simplkz/SIM/actions/runs/42462403836).
- [x] Verify API/Web Actions on the final documentation head; attach exact SHA and run links to draft PR #43 after checks complete.

Only synthetic fixtures and in-memory state. No 1C, CP-007 write change, roles, permissions, schema, main, merge or deployment. Full G0 remains **NOT PASSED**.

## M2 — post-commit response loss and retry (synthetic-only)

- [x] Record the retry/diagnostic/checkpoint contract before adding tests; do not claim exactly-once because the API has no request idempotency key.
- [x] Inject ASGI body-send failure after successful full sync and retry the same snapshot; assert committed records and cursor are preserved and each engine invocation has its own success diagnostic.
- [x] Inject body-send failure after delta commit and retry; assert retry starts from committed cursor 002, adds no fixture record, preserves cursor, and appends a distinct successful diagnostic.
- [x] Confirm no runtime defect; no runtime implementation change.
- [x] API Actions for test SHA `46540c161797520210b4e26f595e2677b8fe4c90`: [run 42463671441: PASS](https://github.com/Simplkz/SIM/actions/runs/42463671441), **224/224 tests** in 26.038 s; push run [42463666661: PASS](https://github.com/Simplkz/SIM/actions/runs/42463666661).
- [x] Verify API/Web Actions for the final documentation SHA; attach exact SHA and run links to draft PR #44.

Only synthetic fixtures/in-memory state. No real 1C, CP-007 write change, roles, schema, permissions, main change, merge or deployment. Full G0 remains **NOT PASSED**.

## M2 — оставшийся контракт ключа идемпотентности (proposal only, 2026-11-08)

- [x] Владелец подтвердил необходимость ключа до автоматических клиентских повторов, scope и минимальные хранимые метаданные без исходного payload.
- [x] Срок хранения оставлен на CP-002/CP-003; API, схема, persistence и runtime не менялись.
- [x] Подготовлены синтетические примеры для повторного и параллельного запроса.
- [ ] Утвердить content-free conflict при повторном ключе с изменённым fingerprint; точный код/HTTP mapping.
- [ ] Утвердить одно исполнение для конкурентных одинаковых запросов: ожидание/присоединение и ограниченный in-progress ответ.
- [ ] Утвердить минимальный replay: исходный статус и result reference/ID без повторного engine run и без хранения полного payload.
- [ ] Утвердить fingerprint inputs, TTL/tombstone, atomic commit и crash recovery после CP-002/CP-003.
- [ ] Лишь после закрытия gates рассматривать синтетическую реализацию; до этого не менять API, схему, persistence или runtime.

PR #26–#47 остаются открытыми draft. CP-007 read-only; Full G0 — **NOT PASSED**.


## M2 — CI-only Next.js to FastAPI loopback acceptance

- [x] Keep the test-only API harness guarded by an explicit CI opt-in; bind it only to 127.0.0.1 and use an in-memory synthetic session map and fixture.
- [x] Exercise the existing same-origin /v1 rewrite from a Playwright browser.
- [x] Cover anonymous 401, authenticated tenant-A read, rejection of tenant B with tenant-A session, isolation of tenant B, and unchanged tenant-A response after denial.
- [x] Clear browser cookies in finally and let Playwright stop both processes; create no database rows or persistent fixtures.
- [x] Record implementation SHA bff7aa825f3f55ba5588c2d7c9dd7fbac1f6d7db: Web run 42473783540 passed (TypeScript, 5/5 Playwright, production build); API run 42473783562 passed (lock/export, loopback migration cycle, 224/224 tests in 36.756s).

No OIDC, real data, 1C, API/runtime permissions, schema, CP-007, Preview API, staging, or production change. Full G0 remains **NOT PASSED**.


## M2 — синтетический browser-to-sync POST

- [x] Через Next.js same-origin rewrite вызвать тестовый FastAPI `POST /v1/synthetic/integration/sync` от tenant A и проверить успешный full sync.
- [x] Сверить стабильность записей/checkpoint, диагностический запуск, `Cache-Control: no-store`, отказ при заголовке tenant B с сессией A и отсутствие изменений состояния после отказа.
- [x] Проверить пустую историю tenant B и гарантированную очистку cookies; использовать только in-memory синтетический harness.
- [x] На SHA `752ac14b462b1c226373e5a1ed40b4f5ca46d347` Web run 42488057235: PASS — TypeScript, 6 Playwright tests (15.3 s), production build.
- [x] Зафиксировать первый run 42487761907: assertion ошибочно требовал одиночное значение `no-store`, браузер вернул объединённое `no-store, no-store`; assertion исправлен без runtime изменений.

PR #50 открыт в draft поверх PR #49. Изменений API/runtime, OIDC, 1С, CP-007, схемы и permissions нет. Full G0 — **NOT PASSED**.


## CP-009 — состояние отсутствующего API-маршрута

- [x] Зафиксировать наблюдение Preview PR #50: `/v1/auth/session` показал Next.js 404, а заголовок рабочего пространства утверждал, что авторизованная сессия не найдена.
- [x] Различать 404 маршрута сессии, 401 отсутствующей сессии и 503 ненастроенного API; при 404 показать пояснение, отключить выбор организации и не отображать записи.
- [x] Добавить синтетический Playwright regression test с HTML 404.
- [x] На SHA `285d60e2a0bc8ceb64189d209c95191e5dd124f1` Web run 42489721668: PASS — TypeScript, 7 Playwright tests (18.8 s), production build.

API/runtime, OIDC, 1С, БД/RLS, CP-007, schema, roles и permissions не менялись. PR #51 — draft поверх PR #50; Full G0 — **NOT PASSED**.


### Follow-up — all workspace status labels

- [x] Confirm in Preview that the header/status chip, as well as the main banner, no longer describes an unavailable API route as an absent session.
- [x] Keep “session not found” specific to the actual unauthenticated 401 state; use API status for missing/unavailable/configuration errors.
- [x] Record intermediate failures: run 42490359242 caught an ambiguous locator; run 42490579840 caught the stale status-chip text. No API/runtime behavior changed.
- [x] Final code SHA `f47a5475a76c051874f7771974095c54e7c2b2e4`: Web run 42490818678 passed TypeScript, 7 Playwright tests (16.2 s), production build.

PR #51 stays draft; no API/OIDC/1C/real data/DB/RLS or CP-007 changes. Full G0 — **NOT PASSED**.


## CP-009 — повторная проверка session API

- [x] Добавить RU/KZ доступную с клавиатуры кнопку повторной проверки в состояниях network unavailable, API not configured и missing route.
- [x] Повторять только `GET /v1/auth/session`; до ответа очистить выбор tenant/legal entity, товары, поставщиков, предложения и поиск.
- [x] Не выбирать tenant автоматически и не открывать рабочие данные до подтверждённой сервером сессии.
- [x] Playwright: восстановление после network failure, отсутствие старых tenant/catalog/supplier данных, фокус и Enter, disabled/loading состояние и отсутствие дублирующего вызова во время запроса.
- [x] Implementation SHA `e25b23e46f72af83281315836f1200b93113bb2d`: Web run [42492600596 PASS](https://github.com/Simplkz/SIM/actions/runs/42492600596), TypeScript, 8/8 Playwright (22.0 s), production build.
- [x] Только UI/CSS и synthetic tests; API contracts, CP-007, schema, roles, permissions, OIDC, 1C и удалённые окружения не менялись.
- [ ] PR #52 оставить draft поверх PR #51; слияние — только по отдельному решению владельца.
- [ ] Full G0 остаётся **NOT PASSED**.


## CP-009 — accessibility matrix for session retry

- [x] Review PR #52: retry remains a same-origin session GET and never grants tenant access; separate interactive control from the live status region.
- [x] Cover synthetic 404, 503, and network failure at desktop and mobile widths with light browser color scheme.
- [x] Check accessible name, keyboard tab/Enter, visible focus, text/focus contrast, button bounds, and no horizontal overflow.
- [x] Confirm recovery uses only two GET requests to `/v1/auth/session`; server response lists tenants but the UI does not auto-select a tenant or show business records.
- [x] Add branch-specific Vercel exclusion at `apps/web/vercel.json` for `codex/sim-cp009-retry-a11y-20261108`. Keep GitHub push Actions enabled. Vercel documents `git.deploymentEnabled` as the branch-scoped deploy control; no Vercel check/status or new deployment bot comment was observed through GitHub for the code SHA.
- [x] Implementation SHA `77b6fb651b4b987e9960e773d3de2c8c8d347bab`: Web run [42494579641 PASS](https://github.com/Simplkz/SIM/actions/runs/42494579641), TypeScript, 14/14 Playwright (35.4 s), production build.
- [x] PR #49–#52 remain open/draft; PR #53 is open/ready for review, stacked on PR #52; no merge, staging or production deployment.
- [x] Preserve Full G0 as **NOT PASSED**.


## CP-009 — bilingual keyboard skip link

- [x] Localize the skip link using the existing Russian and Kazakh dictionary entries.
- [x] Add synthetic Playwright coverage for both accessible names, keyboard Tab focus, Enter navigation to `#main-content`, and locale switching; synthetic 401 session only.
- [x] Add exact-branch Vercel exclusion for `codex/sim-cp009-localized-skip-link-20261108`; GitHub Actions remain enabled.
- [x] Code SHA `f67b7abff06a93e180ccf1eecf8ee3f76eee975c`: push Web run [42499151401 PASS](https://github.com/Simplkz/SIM/actions/runs/42499151401) and PR Web run [42499491490 PASS](https://github.com/Simplkz/SIM/actions/runs/42499491490), both with TypeScript, 15/15 Playwright, production build.
- [x] Draft [PR #54](https://github.com/Simplkz/SIM/pull/54) is stacked on [PR #53](https://github.com/Simplkz/SIM/pull/53). PR #53 is ready/open; #49–#52 remain draft/open.
- [x] No API, CP-007, schema, roles, permissions, OIDC, 1C, or real-data changes. No merge or deployment. Full G0 remains **NOT PASSED**.


## CP-009 — RU/KZ keyboard access and responsive workspace navigation

- [x] Exercise language switcher keyboard use at phone 390px, tablet 768px, and desktop 1280px: Tab focus, Enter, Space, visible focus, correct RU/KZ labels, and no horizontal overflow.
- [x] Exercise workspace navigation by keyboard at all three widths; verify mobile/tablet toggle, accessible nav, and section selection.
- [x] Failure run [42500594238](https://github.com/Simplkz/SIM/actions/runs/42500594238) confirmed focus became inactive after Escape on phone/tablet (21 passed, 2 failed).
- [x] Restore focus to the mobile menu toggle after Escape closes an open menu; do not change desktop behavior.
- [x] Fixed code SHA `14c89dce9431e72153d2db47477a8d82ea150e91`: push run [42500896159 PASS](https://github.com/Simplkz/SIM/actions/runs/42500896159) and PR run [42501098345 PASS](https://github.com/Simplkz/SIM/actions/runs/42501098345): TypeScript, 23/23 Playwright, production build.
- [x] Preserve exact-branch Vercel exclusion `codex/sim-cp009-keyboard-nav-a11y-20261108`; GitHub Actions remain enabled. GitHub exposed no Vercel check/status; external deployment inventory was unavailable.
- [x] Draft [PR #55](https://github.com/Simplkz/SIM/pull/55) stacked on draft [PR #54](https://github.com/Simplkz/SIM/pull/54). PR #53 remains open/ready; #49–#52 remain open/draft.
- [x] No merge, Preview, staging, or production deployment. No OIDC/1C/real data/API/CP-007/schema/roles/permissions changes. Full G0 remains **NOT PASSED**.


## CP-009 — focus handoff after phone/tablet section selection

- [x] Add synthetic keyboard checks at 390px and 768px for selection from mobile navigation.
- [x] Confirm the initial behavior defect: drawer closed and focus became inactive. Run [42502002679](https://github.com/Simplkz/SIM/actions/runs/42502002679): 23 passed, 2 failed.
- [x] Focus the selected section heading after render for phone/tablet navigation; add programmatic tab index and a visible focus indicator. Desktop behavior unchanged.
- [x] Fixed code SHA `a03ef3aa43f16b0db08a7802355a7b5c03da7b0d`: push [42502361001 PASS](https://github.com/Simplkz/SIM/actions/runs/42502361001), PR [42502588804 PASS](https://github.com/Simplkz/SIM/actions/runs/42502588804); TypeScript, 25/25 Playwright, production build.
- [x] Preserve exact-branch Vercel exclusion for `codex/sim-cp009-nav-focus-20261108`; no Preview/deployment work.
- [x] Draft [PR #56](https://github.com/Simplkz/SIM/pull/56) stacked on draft [PR #55](https://github.com/Simplkz/SIM/pull/55). PR #49–#55 remain open/unmerged.
- [x] No API, CP-007, schema, roles, permissions, OIDC, 1C, or real-data changes. Full G0 remains **NOT PASSED**.



## CP-009 — проверка фокуса всех разделов на телефоне и планшете

- [x] Добавлены синтетические Playwright-сценарии для клавиатурного выбора «Обзора», «Каталога» и «Поставщиков» на ширинах 390 и 768 px.
- [x] Для каждого раздела проверены первый выбор и повторный выбор активного пункта, закрытие навигации, видимость выбранного заголовка и индикатор фокуса. Все шесть сочетаний прошли; нового дефекта не обнаружено, runtime-код не менялся.
- [x] SHA проверки `a42dcf1156bd998aa452eecfc4856087c478e52f`: push Web run [42504541016 — PASS](https://github.com/Simplkz/SIM/actions/runs/42504541016), PR Web run [42504808416 — PASS](https://github.com/Simplkz/SIM/actions/runs/42504808416): TypeScript, 29/29 Playwright, production build.
- [x] Для ветки `codex/sim-cp009-nav-all-sections-20261108` сохранено `git.deploymentEnabled: false`; Preview не запускался.
- [x] Draft [PR #57](https://github.com/Simplkz/SIM/pull/57) создан поверх draft PR #56. Full G0 остаётся **NOT PASSED**.

## ZITADEL browser logout CSRF hardening

A focused review found that the browser OIDC logout route revoked the SIM session without checking request origin. The route now rejects missing or foreign origins before touching the session store; it compares the request origin with the configured callback URI origin and permits a same-origin Referer fallback only when Origin is absent. Synthetic ASGI regression tests cover same-origin success, foreign/missing-origin refusal without revocation, and the Referer fallback. GitHub Actions must still execute these checks; no hosted ZITADEL flow has run.

## CP-009 local synthetic acceptance update (2026-12-04)

- [x] Add a localized polite screen-reader announcement for RU/KK switching on the entry screen; auth behavior is unchanged.
- [x] Full local synthetic Playwright: **39/39 passed**, 1.2 min, exit code 0, including all three loopback scenarios.
- [x] TypeScript: `npm.cmd run typecheck`, PASS, exit code 0.
- [ ] Production build remains unresolved: Next.js 15.5.28 returned exit 1, `EPERM` creating `.next/types/app/workspace`; parent ACL grants the current user Full Control and the failure target was absent. Preserve the standard config and investigate only with new evidence.
- [x] Preserve the existing user diff in `apps/web/tests/cp009-web.spec.ts`; no auth/API changes, `.env`, OIDC, 1C, commit, push or deployment.
- [ ] Keep Full G0 **NOT PASSED** and M2 Runtime **BLOCKED**.

## CP-009 — EPERM investigation follow-up (2026-12-04)

- [x] Inspect the exact target `.next/types/app/workspace`, parent attributes/ACL, listeners, and running Node/Python/uv processes.
- [x] Direct Node create/remove probe at the exact absent target passed; this rules out a persistent ordinary directory-write denial in that probe only.
- [x] Record that the process is low-integrity, but SACL inspection is unavailable (`SeSecurityPrivilege` absent); Defender preferences/event log and file-handle tracing are unavailable in this environment.
- [ ] Root cause is still **unconfirmed**. Do not change `next.config.ts` or use `distDir` as a workaround without new evidence.
- [ ] Rerun TypeScript, complete Playwright, and standard production build only after a confirmed cause/fix; preserve all existing diffs.

## CP-009 — повторный локальный loopback и Windows build (2026-12-04)

- [x] Полный Playwright: **39/39 passed**, 59.2 s, exit 0; включены 3 синтетических FastAPI loopback-сценария. Для штатного завершения runner FastAPI и Next.js запускались отдельно, временный config отключал только Playwright-управление серверами и затем был удалён; порты 4173/4174 освобождены.
- [x] npm.cmd run typecheck: PASS, exit 0.
- [x] Зафиксирован повторный стандартный build failure: Next.js 15.5.28, EPERM: operation not permitted, mkdir .next/server/app/workspace, exit 1.
- [x] Временный Node fs hook подтвердил caller webpack mkdirp → emitFiles; в успешном проходе два повторных mkdir получили EEXIST, build завершился. После него стандартный build тоже прошёл, exit 0.
- [ ] Источник intermittent EPERM остаётся **неподтверждённым**: прямые create/remove probes и ACL успешны; повторные EEXIST сами по себе не доказывают причину EPERM. Не менять next.config.ts и не добавлять distDir workaround без нового доказательства.
- [x] Сохранены пользовательские diff, включая apps/web/tests/cp009-web.spec.ts; .env, auth, API, OIDC, 1С, commit, push и deployment не затрагивались. Full G0 — **NOT PASSED**, M2 Runtime — **BLOCKED**.

## CP-009 — Windows FileIO / mkdir callsite follow-up (2026-12-04)

- [x] Reproduced standard Next.js 15.5.28 build failure at .next/types/app/workspace.
- [x] Temporary Node hook captured the failing async fs.mkdir: target absent before request, EPERM (-4048), caller Next bundled Webpack mkdirp → emitFiles → WriteFileJob.ondone. The same build created .next/server/app/workspace once; a duplicate mkdir returned EEXIST.
- [x] Direct Node sync/callback/promises create-remove probes at the exact types target passed 15/15; ACL grants the current user Full Control; path is not a reparse point.
- [x] Tried built-in WPR FileIO trace; WPR refused to start with 0x80070005 Access is denied and did not record.
- [ ] The caller is identified, but the underlying Win32 access-denied cause is still unknown. No runtime/config fix is supported by the evidence; do not change next.config.ts or add a distDir workaround. Rerun TypeScript, full Playwright and standard build only after evidence supports a fix.
- [x] Temporary hook/logs removed; no .env, OIDC/1C, commit, push or deployment. User diff in apps/web/tests/cp009-web.spec.ts preserved. Full G0 — NOT PASSED; M2 Runtime — BLOCKED.

## CP-009 — RU/KK cross-tab preference check (2026-12-06)

Added a synthetic browser case for the entry screen and workspace in two same-origin tabs. It checks RU→KK and KK→RU propagation, resetting to RU when `sim.locale` is removed in the other tab, and continued keyboard use after that tab closes. The focused case passed **1/1 (11.7 s, exit 0)**; the complete `cp009-entry-locale.spec.ts` file passed **9/9 (16.2 s, exit 0)** on Chromium. The tests used synthetic responses only.

`git diff --check` and `npm.cmd run typecheck` passed (exit 0). Standard production build on Next.js 15.5.28 failed (exit 1): `EPERM: operation not permitted, mkdir 'C:\Users\ecogr\Documents\Codex\2026-11-09\SIM\apps\web\.next\server\app\workspace'`. The exact system cause remains unknown; no source/build configuration workaround was applied. The managed Playwright `webServer` attempt did not return a final summary and was interrupted; successful results above came from an externally started local Next.js server and a temporary Playwright config without `webServer`, which was removed afterward. The server was stopped and checked ports were free before build.

The pre-existing user diff in `apps/web/tests/cp009-web.spec.ts` remains untouched (`12` insertions, `2` deletions). No `.env`, secret, hosted ZITADEL, 1C, commit, push, or deployment was used. Full G0 remains **NOT PASSED**; M2 Runtime remains **BLOCKED**.

## CP-009 — полный локальный повтор (2026-12-06)

После разрешения локального loopback для этой тестовой сессии синтетические FastAPI и Next.js отвечали на `127.0.0.1:4174` и `:4173`. Полный Playwright завершился штатно: **40/40 passed (1.0 min), exit 0**, включая три синтетических loopback сценария и тест межвкладочной синхронизации RU/KK. Для устранения зависания teardown Playwright использовал временную копию конфигурации с `reuseExistingServer: true` и заранее поднятые серверы. Временная конфигурация удалена; оба принадлежащих тесту сервера остановлены. Наблюдаемая проблема штатного harness — отсутствие итоговой сводки при управляемом им lifecycle `webServer`; точный источник ожидания/зависания внутри Windows process tree не установлен.

`git diff --check` — **PASS, exit 0**; `npm.cmd run typecheck` — **PASS, exit 0**. Обычный `npm.cmd run build`, запущенный после остановки Next.js и проверки свободных портов, завершился **PASS, exit 0** на Next.js 15.5.28; static pages **5/5**. На этот раз `EPERM` не воспроизвёлся. Перед сборкой `.next/server/app/workspace` был обычным каталогом с ACL Full Control для текущего пользователя; Node и listeners отсутствовали. Точный системный источник прежнего intermittent `EPERM` остаётся **неизвестным**: текущий процесс не администратор, WPR не записывал трассу; код и `next.config.ts` не изменялись, workaround для `distDir` не применялся.

Пользовательский diff `apps/web/tests/cp009-web.spec.ts` сохранён (12 добавлений, 2 удаления). Никаких `.env`, секретов, OIDC, 1С, commit, push или deployment не было. Full G0 остаётся **NOT PASSED**, M2 Runtime — **BLOCKED**.

## CP-009 — повтор проверок (2026-12-06)

- [x] Ветка `codex/sim-cp009-entry-bilingual-20261110`, SHA `fcb58d57b96903697886d05e68415e29f499559d`; `git diff --check` — PASS, exit 0.
- [x] TypeScript (`npm.cmd run typecheck`) — PASS, exit 0.
- [x] Полный синтетический Playwright — 40/40 passed, 1.1 min, exit 0, включая 3 loopback-сценария; временный config удалён, тестовые серверы остановлены.
- [ ] Стандартный production build при остановленном Next.js — FAIL, exit 1, Next.js 15.5.28: EPERM при `mkdir .next/types/app/workspace`.
- [x] После отказа target отсутствует, parent — обычный каталог с Full Control для `LENOVO\ecogr`; Node/Python процессов и listeners на 4173/4174 нет.
- [x] Доступная привилегированная FileIO ETL от 2026-12-04 показывает успешное создание `.next/server/app/workspace`; `STATUS_ACCESS_DENIED` в ней относится к `C:\Program Files\nodejs\node.exe`, а не целевому `.next` пути. Эта трасса не совпадает по времени с текущим отказом; WPR сейчас не записывает.
- [ ] Причина intermittent EPERM остаётся **неизвестной**. Не менять код/`next.config.ts` и не применять `distDir` workaround без трассы самого сбойного вызова и подтверждённого системного отказа.
- [x] `apps/web/tests/cp009-web.spec.ts` сохранён без изменений в этом прогоне (12 добавлений, 2 удаления). Нет `.env`, OIDC/ZITADEL, 1С, commit, push или deployment.
- [x] 2026-12-07: текущая сессия не elevated; `wpr -start FileIO -filemode` отказал с `0x80070005 Access is denied`, `wpr -status` — not recording. Новый ETL не создан; повторные проверки после исправления отложены, поскольку причина ещё не подтверждена.


## CP-009 — мобильные карточки предложений поставщиков (2026-12-07)

- [x] Показывать условия количества в мобильных карточках предложений; переводить известные RU/KK-коды, сохранять неизвестные коды без догадок.
- [x] Синтетический Playwright: мобильное загруженное состояние, переключение RU/KK, сохранение названия/суммы предложения и отсутствие повторной загрузки.
- [x] Web Actions для кода SHA `6467843501799ba0688bc3b2232f15256941dd45`: [push 47838680872 PASS](https://github.com/Simplkz/SIM/actions/runs/47838680872), [PR 47838701996 PASS](https://github.com/Simplkz/SIM/actions/runs/47838701996); TypeScript PASS, Playwright 43/43 PASS, Next.js 15.5.28 production build PASS.
- [x] Ветка `codex/sim-cp009-mobile-offer-cards-20261207` отключена от Preview в `apps/web/vercel.json`; автоматический Preview этой ветки не запускался.
- [ ] Review и отдельное решение владельца по PR [#65](https://github.com/Simplkz/SIM/pull/65); он остаётся open draft и stacked поверх #64.
- [ ] CP-009 не закрывает CP-007 и не меняет права записи; Full G0 **NOT PASSED**, M2 Runtime **BLOCKED**.

## CP-009 — мобильная читаемость карточек предложений (2026-12-08)

- [x] До изменения CSS зафиксирован критерий на 320 CSS px: семантический список, отсутствие искусственных фокусируемых элементов, минимум 12 px для метаданных и 14 px для заголовка, контраст не ниже 4.5:1, отсутствие обрезания и горизонтальной прокрутки; это baseline SIM, не WCAG-сертификация.
- [x] Новый синтетический Playwright тест подтвердил исходный дефект: вычисленный размер текста метаданных был 11 px вместо baseline 12 px.
- [x] Исправлена только типографика карточек: метаданные 12 px, заголовок 14 px; fixture и API значения не менялись.
- [x] На code SHA `989ece8cf22b199e5e0f9931be08521366c3d672`: [Web push 47899653308 PASS](https://github.com/Simplkz/SIM/actions/runs/47899653308), TypeScript PASS, Playwright 44/44 PASS, production build PASS (Next.js 15.5.28).
- [ ] [Web PR run 47899658102](https://github.com/Simplkz/SIM/actions/runs/47899658102) был queued на момент записи; ждать фактического завершения перед отметкой как пройденного.
- [x] Ветка `codex/sim-cp009-mobile-card-a11y-20261208` отключена от Vercel Preview; deploy не запускался.
- [ ] PR [#66](https://github.com/Simplkz/SIM/pull/66) оставить открытым draft до отдельного решения; родительские #63–#65 не менять.
- [ ] Full G0 остаётся **NOT PASSED**; M2 Runtime — **BLOCKED**.

### CI note (2026-12-08)

- [x] Recorded exact status for docs head `6e6189f144a0c89345d95d456f61daddae9f2776`: [push 47900043228](https://github.com/Simplkz/SIM/actions/runs/47900043228) ended `startup_failure` before any job; GitHub refused rerun (403, workflow run cannot be retried). [PR run 47899977993](https://github.com/Simplkz/SIM/actions/runs/47899977993) remained queued at the latest check. These statuses do not supersede the successful code-sha push run; no Actions success is claimed for the documentation SHA.
