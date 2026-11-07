# SIMA 3.0 — запись baseline и первичный аудит M0

> **Brand context (2026-11-07):** this audit records the SIMA-named baseline as inspected on 2026-11-06. The current product name is SIM; historical product wording, paths, branches and compatibility identifiers below are intentionally preserved.

**Дата решения:** 2026-11-06  
**Основание:** владелец принял `SIMA_3_0_Master_TZ.docx`, версия 1.0 от 2026-11-06, как новый продуктовый baseline SIMA 3.0.  
**Статус M0:** начат; первичная инвентаризация GitHub-снимка выполнена, полный M0 review и exit criteria ещё не закрыты.  
**Ограничение данных:** действует LIMITED GO только для синтетических данных. Полный G0 — **NOT PASSED**.

## 1. Решение о целевом продукте

SIMA 3.0 — управленческая Decision Intelligence система поверх 1С и других ERP. Она показывает проверенное состояние бизнеса, объясняет причины отклонений и помогает подготовить согласуемое действие. SIMA не заменяет 1С, бухгалтерию или WMS и не создаёт второй контур учёта.

Первый целевой сегмент — непродовольственные импортёры, оптовики и дистрибьюторы Казахстана, использующие 1С:УТ для Казахстана. Первым результатом после безопасного подключения должны стать фактические показатели и 3–5 проверяемых управленческих сигналов с периодом, источником, свежестью, формулой, версией расчёта и ограничениями.

Принятая целевая последовательность:

1. **M0 — Freeze & Audit:** зафиксировать снимок, инвентаризировать модули, формулы, тесты и миграции, оформить переходный ADR.
2. **M1 — Contract Foundation:** канонические контракты, владение источниками, permissions и синтетические fixtures.
3. **M2 — 1C Connector:** read-only адаптер 1С:УТ KZ, mapping, синхронизация, качество данных и reconciliation.
4. **M3 — Dashboard:** KPI с доказательствами, свежестью, drill-down и честными состояниями ошибок/пустых данных.
5. **M4 — Decision Engine:** детерминированные рекомендации и согласуемые закупочные черновики.
6. **M5 — Cash/Scenario:** бюджеты и what-if сценарии после проверки ценности.
7. **M6 — SIMA Ask:** необязательный AI gateway только как интерфейс к разрешённым инструментам и данным.
8. **M7 — Controlled Writeback:** отдельный gate и ADR до любой записи обратно в 1С.

M0–M4 — заявленный приоритет для будущего пилота, но не разрешение на пилот. Правовые, финансовые и инфраструктурные проверки G0 остаются обязательными.

## 2. Зафиксированный снимок и состояние GitHub

Аудит выполнен по GitHub tree SHA `0efa9b6a9dd5d086d3f147535bc1a64d4ec256b1` (95 файлов) — head ветки `codex/sima-cp012-xlsx-parser-20261106`, PR [#14](https://github.com/Simplkz/SIM/pull/14). PR #14 открыт как draft и основан на ветке `codex/sima-cp012-csv-parser-20261106`; слияния не выполнялись. Ветки CP-009…CP-012 образуют незавершённую последовательность изменений. Ветка `main` на момент аудита содержит только короткий README, поэтому текущий проверяемый каркас живёт в feature-PR, а не в main.

На head #14 GitHub Actions завершились успешно:

- API run [42262769562](https://github.com/Simplkz/SIM/actions/runs/42262769562) — lock/export, миграционный цикл, readiness и 117/117 синтетических тестов.
- Web run [42262769615](https://github.com/Simplkz/SIM/actions/runs/42262769615) — TypeScript, Playwright 4/4 и production build.

Это CI доказательства синтетического scope; они не означают независимый аудит, hosted Preview, G0 sign-off или production readiness. M0 ветка создаётся от этого immutable snapshot, без перемещения или удаления исходных веток.

## 3. Первичная инвентаризация текущего кода

| Область | Что найдено в SIMA | Решение для перехода |
|---|---|---|
| API/runtime | FastAPI, Python lock/export, PostgreSQL/Alembic, health/readiness и GitHub Actions | Сохранить как основу модульного монолита; провайдера hosting пока не выбирать без CP-003 доказательств |
| Tenant/auth/RLS | Миграции 0001–0003, identity, provider-neutral OIDC token verification, server sessions, tenant context и синтетические RLS контракты | Сохранить инварианты tenant/legal-entity isolation. Браузерный OIDC authorization-code/PKCE, provider, MFA и onboarding ещё не подключены |
| Audit/outbox | Миграция 0004, append-only audit/outbox и one-shot dispatcher/handler contracts | Сохранить транзакционность и изоляцию; долгоживущий worker/scheduler и бизнес-handler ещё не реализованы |
| Каталог/поставщики | Миграции 0005–0007; каталожные и supplier/offer данные с read-only API и тестами tenant/legal-entity границ | Сохранить как кандидата в canonical read model, но согласовать внешние ключи, source ownership и маппинг 1С в M1/M2. Запись остаётся запрещена |
| Web | Next.js/TypeScript shell и рабочее пространство; в feature stack — read-only tenant-scoped каталог/поставщики | Сохранить доступность и API boundary; перепроектировать основные экраны под SIMA 3.0 после M1/M2. Не создавать фиктивные KPI |
| Файлы | Синтетические in-memory CSV и read-only XLSX parser с явными лимитами caller-а | Сохранить как ограниченный parser/резервный канал. Это не upload, интеграция, хранилище или импорт в доменные записи |
| Расчётные эталоны | `cp001_control_cases.v1.json` и Decimal regression tests для синтетической арифметики | Сохранить как контрольные fixtures. В текущем SIMA snapshot нет production costing/налогового движка и нет квалифицированного финансового sign-off |
| Интеграция/аналитика/решения | Профили 1С, connector/agent, каноническая синхронизация, data-quality projections, KPI dashboard и Decision Engine не найдены как реализованные runtime функции | Новые домены M1–M4; сначала контракты и synthetic tests, затем вертикальные increments |

Инвентаризация основана на GitHub tree и проектных статус-документах; это не полный security/code review. Текущий тестовый набор и миграции остаются на своих ветках до решения по review/merge.

## 4. Карта миграций и API на snapshot #14

### Alembic migrations

| Revision | Объекты |
|---|---|
| 0001 | `users`, `tenants`, `legal_entities`, `memberships`, `membership_legal_entity_scopes` |
| 0002 | `auth_identities`, `app_sessions`, `oidc_login_challenges`, `oidc_token_exchanges` |
| 0003 | Tenant RLS для identity/legal-entity scope; policies проверяют установленный серверный контекст |
| 0004 | `audit_events`, `outbox_events`, `inbox_events` |
| 0005 | `catalog_units`, `catalog_categories` и revisions, `catalog_products` и revisions, `catalog_product_packages`, `catalog_attribute_definitions`, `catalog_attribute_values` |
| 0006 | `suppliers` и revisions, `supplier_identifiers`, legal-entity links, product mappings, offers и offer versions, quantity terms |
| 0007 | Ограниченные supplier read functions/grants; таблицы suppliers остаются недоступны прямым grants app role |

В Alembic цепочке 0001–0007 нет 1С connection/sync-run, canonical external-record inbox, sales/returns, stock snapshots/movements, KPI projections, recommendations, scenarios или purchase-order доменных таблиц SIMA 3.0. Они являются будущими решениями M1–M4, а не скрытой готовой функцией.

### API и web surface

В API проверены route decorators: auth challenge/session, tenant-context, logout; legal-entity/catalog read; supplier-card/offer-version read. Catalog и supplier mutation routes существуют как закрытые stubs и возвращают 403 `*_write_not_authorized`; они не являются CRUD. На snapshot нет routes для 1С integrations/sync, dashboard KPI, recommendations, scenarios, orders, AI assistant или writeback.

Web snapshot содержит `/` и `/workspace`, workspace sections overview/catalog/suppliers и CP-009 Playwright contracts. Это shell с подключаемой read-only session/API поверх unmerged PR stack, не реализованный SIMA 3.0 dashboard и не доказательство работающего OIDC браузерного входа.

### Test map

API tests разделены по auth/OIDC/RLS, audit/outbox, catalog/supplier contracts, health/config, control-case fixture и CSV/XLSX parsing. Web содержит CP-009 Playwright contracts. GitHub run #14 подтверждает 117/117 API тестов и 4/4 Playwright. Покрытие не включает фактический 1С connector, KPI/decision rules, load/reconciliation тесты или real-provider login.

## 4. Формулы, тесты и безопасное сохранение

В SIMA уже есть синтетические CP-001 контрольные кейсы и регрессионные проверки арифметики, но отсутствует внедрённый production расчётный движок. Старые costing/FX/tax наработки CostPilot нельзя считать автоматически перенесёнными или утверждёнными. Перед доменной реализацией нужно сопоставить исходные формулы, эталонные входы/выходы, версии, округление и источники данных; любое расхождение оформлять отдельным решением с финансовой проверкой.

Существующий CI содержит синтетические unit/API/SQL contracts и браузерные проверки каркаса. Эти проверки следует сохранить и дополнять контрактными и интеграционными тестами для 1С, freshness, reconciliation, KPI, рекомендаций и согласований. Ни одна метрика не должна отображаться как факт без валидированного источника и состояния качества.

## 5. Соответствие Master TZ и пробелы

ТЗ не разрешает скрыто считать существующие CP-функции полноценными версиями SIMA 3.0:

- CP-004–008 дают полезную платформенную основу, но не закрывают production worker, реальный OIDC lifecycle и G0.
- CP-009 — начальный shell, а не целевой рабочий стол из ТЗ.
- CP-010/011 — синтетический read-only каталог/поставщики, а не синхронизация с 1С.
- CP-012 — parser без hosted upload, storage, постоянного retention или доменного применения. В Master TZ ручной CSV/Excel остаётся вспомогательным каналом, не главным UX.
- Нет 1С профиля/адаптера, тестовой базы и ответственного 1С-разработчика; не определены конкретный релиз, расширения и опубликованные объекты.
- Нет достоверных источников для фактических продаж, возвратов, себестоимости, резервов, входящих поставок, денежного капитала и их свежести.
- Нет реализованных M3–M7 доменов: KPI dashboard, recommendations, закупочные workflow SIMA 3.0, Cash Guard/Scenario Lab, AI gateway и controlled writeback.
- CP-002/CP-003/DR не закрыты. Владелец ранее указал, что юрист РК и бухгалтер/налоговый специалист не назначены; статус таможенного эксперта не определён. Реальные регионы/обработчики/retention, инфраструктурные предложения, измеренные RPO/RTO и restore rehearsal не подтверждены.

## 6. Что сохраняем, что меняем, что откладываем

**Сохраняем:** tenant/legal-entity separation, deny-by-default RLS, аудируемые транзакции, синтетические fixtures, проверки изоляции, lockfiles/CI, source/evidence discipline и ручное согласование действий.

**Перепроектируем:** прежний roadmap и целевой UX SIMA 1.0/2.0 заменяются фазами M0–M7 Master TZ. Каталог и поставщики переходят к модели источника из 1С плюс SIMA-owned аннотации/предложения, без массовой записи в 1С в R1.

**Сохраняем только как возможную внутреннюю основу:** CostPilot costing, ручную загрузку таблиц, публикации снимков, потребность и проекты закупки. Для каждого переноса требуется map поведения, версионирование, тесты и план отката. Нельзя считать старый UI главным UX или автоматически переносить legacy-схему.

**Откладываем:** внешние AI-вызовы, автономные закупки/платежи, полную запись в 1С, реальную передачу/хранение документов и все клиентские данные до соответствующих решений и gate.

Физическое удаление кода/данных, закрытие PR и слияние веток этим решением не выполняются.

## 7. M0 exit checklist

| Критерий | Статус |
|---|---|
| Immutable GitHub snapshot и открытый PR/CI state зафиксированы | Выполнено для head #14; исходные ветки не менялись |
| Верхнеуровневая инвентаризация runtime, migrations, tests и web выполнена | Выполнено по GitHub tree; требуется review полноты |
| CP-001 fixture и формульные ограничения отмечены | Выполнено на уровне реестра; профессиональная проверка открыта |
| Детальная карта зависимостей по маршрутам, таблицам, формулам и миграциям | Открыто |
| Migration/rollback и feature-flag plan по каждому сохраняемому legacy-поведению | Открыто |
| Transition ADR принят и документы/реестр задач приведены к одному baseline | Начато этой записью; требуется независимый review |
| CP-002/003, DR и G0 подтверждены доказательствами | Не выполнено; G0 NOT PASSED |
| CI на M0 ветке | Web run 42272874303 PASS на commit `b4fb1d9453a2e54e26385ac0ed47f3b1ab866ced`: TypeScript, Playwright 4/4, production build; API workflow не запускался, поскольку PR документационный и API-код не менялся |

## 8. Следующие действия

1. Независимо проверить этот M0 inventory и подтвердить границы перехода, не сливая PR автоматически.
2. Завершить детальную карту текущих доменных объектов, миграций, тестов и источников контрольных формул.
3. Добавить migration/rollback/feature-flag план для переносимых CostPilot сценариев.
4. Сформировать M1 canonical contracts для 1С envelope, tenant/entity/warehouse scope, source revision, currency/unit и quality/freshness; все fixtures синтетические.
5. Только после этого строить M2 read-only connector, затем M3/M4 вертикальными increments.
6. Параллельно закрывать CP-001 экспертную проверку, CP-002 правовую/налоговую проверку и CP-003/DR инфраструктурные доказательства. До этого реальная 1С, реальные данные и пилот запрещены.

## 9. Неизменённые ограничения

Только синтетические данные и отдельные GitHub feature-ветки. Не обновлять `main`, не сливать CP-PR цепочку, не развёртывать Preview/staging/production, не настраивать OIDC провайдера, не добавлять клиентские файлы/секреты, не менять налоговые/валютные/расчётные правила и не включать запись в 1С.

## 10. Расширенный реестр CostPilot → SIMA 3.0 (GitHub-only, 2026-11-07)

### Снимки и границы доказательств

| Репозиторий и ref | Commit | Git tree | Сравнение с main |
|---|---|---:|---|
| Simplkz/CostPilot:main | d00cb5fd87fa90cdc4a010c74baf7d9acfc598af | 65 файлов | База сравнения |
| Simplkz/CostPilot:codex/sima-foundation-20261105 | 22174943367aca3104a0e0ede43b4b475792382c | 173 файла | 34 коммита вперёд, 0 позади; 135 путей в compare: 108 добавлено, 27 изменено, удалений нет |
| Simplkz/SIMA:codex/sima-3.0-m0-audit-20261106 (PR #15 initial audit) | 8045099d222f13dc251f5a4ec48c1b720ddc27e4 | 97 файлов | 96 файлов добавлено и README изменён относительно тогдашнего SIMA main; ветка основана на незлитом PR #14 |
| Тот же SIMA PR #15 после расширенного inventory | 67b8d81d996d590f8a9194ee176b824230f93f94 | Те же 97 путей | Только документационные уточнения; код/схема не менялись |

Снимки получены через GitHub Trees/Compare API; это inventory отслеживаемых файлов, а не файловой системы или базы данных. В legacy CostPilot branch смешаны Next.js приложение, отдельные документы/API-заготовки SIMA и тесты. SIMA — самостоятельный репозиторий и отдельная история: исходный код или база CostPilot не переносились автоматически. Git history/ветки сохранены.

**Не смешивать следующие категории:** (1) код и SQL-файлы GitHub — перечислены ниже; (2) история/ветки — не изменялись; (3) локальные копии — в этом задании не создавались и не инспектировались, поэтому их наличие/содержимое не подтверждается; (4) базовые данные в Supabase/PostgreSQL — не входят в Git tree, не запрашивались и не менялись; (5) синтетические тестовые fixtures — кодовые примеры и disposable test records, не реальные клиенты. Удаление локальных папок или удалённых DB-данных этим аудитом не подтверждается и не предлагается.

### CostPilot: runtime, API, данные и тесты

Legacy ветка — Next.js 15/React 19/TypeScript 5.8 app с Supabase JS/SSR; прямые browser/server Supabase клиенты подключены через src/lib/supabase/{browser,server,config}.ts. Пакеты и lock находятся в package.json/package-lock.json: Next, React, Supabase, ExcelJS, SheetJS XLSX tarball, pdfjs-dist, mammoth, lucide-react; dev/test — Playwright, TypeScript, Node types, PostgreSQL client и Supabase CLI. Engine в manifest — Node 26.13.0/npm 11.20.0. Локальные .env*, Supabase temp state, node_modules, Next/Playwright outputs, DB dumps/backups перечислены в .gitignore; в Git tree проверен только .env.example, локальные env/secrets не инспектировались. В vendor имеются public/vendor/pdf.worker.min.mjs и public/vendor/THIRD-PARTY-NOTICES.txt — notice необходимо сохранять вместе с worker.

**Маршруты UI:** /, /analytics, /catalog, /contacts, /e2e-assistant, /faq, /inventory, /procurement, /profile, /replenishment, /tariffs. Основной flow расположен в src/app/workspace.tsx; панели и shell — src/app/{approval-panel,scenario-panel,team-panel,plan-admin-panel,plan-usage}.tsx, src/app/ui/*, а отдельные экраны — в каталогах соответствующих страниц. HTTP route handlers: POST /api/assistant/expenses, POST /api/assistant/guide, POST /api/exports/xlsx, POST /api/features/authorize, GET /api/rates. Server handlers используют Supabase server client; курсный endpoint разбирает опубликованный NBK RSS/XML, а не реализует полный policy/versioned FX service.

**21 SQL migrations в supabase/migrations/** (в текущем наборе RLS включён для создаваемых tenant/org tables; точные политики/RPC находятся в исходных файлах):

| Migration | Таблицы/операции |
|---|---|
| 202610310001_initial_schema.sql | organizations, memberships, plans, subscriptions, shipments, shipment_lines, shipment_expenses, tax_profiles, shipment_versions, audit_events; membership/role helpers, bootstrap, save/archive shipment, organization creation |
| 202611010001_idempotent_shipment_saves.sql | Идемпотентная процедура save_shipment |
| 202611020001_shipment_scenarios.sql | shipment_scenarios |
| 202611030001_organization_members.sql, 202611030002_member_list_email_text.sql | organization_invitations, members/invite/role/acceptance RPC |
| 202611040001_shipment_approvals.sql, 202611040002_immutable_audit_events.sql | Approval guard/request/approve/reject/history и неизменяемость audit events |
| 202611050001_plan_enforcement.sql–202611050004_gate_approval_history.sql | Entitlement/capacity/feature gating и защищённая история согласований |
| 202611050005_platform_plan_admin.sql, 202611050006_platform_admin_lifecycle.sql, 202611060001_admin_assign_subscription_plan.sql | platform_admins, platform_plan_audit_events, platform admin lifecycle, plan/subscription RPC и audit |
| 202611070001_inventory_snapshot_imports.sql | inventory_import_batches, save import RPC |
| 202611080001_shared_catalog.sql, 202611110001_supplier_details_and_shipment_links.sql | catalog_products, catalog_warehouses, catalog_suppliers, supplier_product_offers, shipment/catalog links |
| 202611090001_inventory_publications.sql | inventory_publications, inventory_publication_lines, inventory_publication_previews, preview/publish/compensate RPC |
| 202611100001_manual_replenishment_needs.sql, 202611120001_replenishment_threshold_policies.sql | replenishment_needs, replenishment_threshold_policies и ручные save/delete RPC |
| 202611130001_procurement_drafts.sql | procurement_drafts, procurement_draft_lines |

Ключевые границы CostPilot — организация/membership и ролевые проверки в policies/RPC; сценарии, поставщики, approvals, platform admin, публикации остатков и draft procurement имеют отдельные проверки. Это не переносимая SIMA permission matrix: SIMA текущий каталог остаётся read-only и использует tenant/legal-entity scopes.

**Тестовая карта CostPilot:** 16 unit-файлов src/lib/*.test.ts (calculation, NBK rates, imports, catalog validation/search/errors, AI assistant, inventory import/publication, price variants, procurement draft, replenishment, save errors, scenarios, shipment export, analytics); 8 SQL PgTAP-файлов в supabase/tests/; 17 Playwright E2E-файлов в e2e/ (approval, catalog, navigation, AI, procurement/replenishment, network retry, memberships, plan/admin, themes, workspace). Эти tests/fixtures не равны производственным данным и не доказывают production readiness.

### Формулы и контрольные примеры — legacy reference, не утверждённая методика

В src/lib/calculation.ts денежные расчёты выполняются JS number: закупка — сумма qty × unit price × invoice FX; распределяемые расходы учитывают метод value/quantity/weight/volume/manual; база импортного НДС задаётся как purchase base + cost-classified expenses; НДС прибавляется в себестоимость, когда входной флаг importVatIncluded включён; затем применяются markup, sales-tax input, revenue/profit/margin и cost multiplier. Точные semantics — только код, а не правовое/налоговое одобрение. В codex/sima-foundation-20261105 единственное изменение относительно CostPilot main в этом файле — добавлено необязательное ProductLine.productId; формулы этой функции по diff не изменялись. В src/lib/calculation.test.ts есть искусственные контрольные значения распределения/НДС/markup; код остаётся reference и не является официальным эталоном Казахстана. src/lib/nbk-rates.ts — XML parser/nominal normalization/date conversion, не versioned source-of-truth policy. Требуются Decimal/rounding contract, экспертная налоговая/бухгалтерская проверка и сопоставление к SIMA fixture до любой миграции; в этом PR формулы не меняются.

В SIMA сохранён apps/api/tests/fixtures/cp001_control_cases.v1.json, версии 1.0.0, три синтетических кейса KZ-01/EA-01/IM-01. Файл прямо помечен arithmetic_only_pending_professional_review; фиктивные курсы не являются источником FX, а tax_conclusion=false. Это единственная переносимая контрольная основа сейчас, но она не заменяет CostPilot production calculator и требует финансово-налогового sign-off.

### Реестр решений по legacy-компонентам

| Компонент и точные пути | Зависимости/потребители | Решение | Замена в SIMA 3.0 и условие перехода |
|---|---|---|---|
| Калькулятор и price/scenario logic: src/lib/calculation.ts, price-variants.ts, scenarios.ts, tests; UI src/app/workspace.tsx, scenario-panel.tsx | Current shipment state, stored expenses, FX fields, exports; JS numeric behavior | **Сохранить как неизменный reference; перенос отложить** | SIMA CP-001 fixture не является движком. Новая методика/Decimal rules и versioned golden cases согласуются в M1/M4; до review ничего не портировать |
| Shipment form, approval, export: src/app/page.tsx, workspace.tsx, approval-panel.tsx, src/lib/shipment-export.ts, src/app/api/exports/xlsx/route.ts; migrations initial/approval | Supabase RPC/save/history, organization roles, shipment_lines/expenses/versions, XLSX export | **Заменить UX поэтапно; поведение сохранить до parity** | SIMA shell не имеет настоящей сессии/API write, shipment/approval/export эквивалента нет. Закрыть M1 contract и synthetic parity/security tests, затем migration/rollback |
| Общий каталог и поставщики: src/app/catalog/*, src/lib/catalog-{validation,search,error}.ts, product-import.ts; migrations 202611080001, 202611110001; SQL/E2E catalog tests | Organization-scoped tables, supplier offers, shipment link RPC; manual/file imports | **Адаптировать модель/тесты; не копировать схему** | SIMA Alembic 0005–0007 содержит собственные revisions/read API и legal-entity visibility; запись закрыта. Нужны 1С source ownership, identifier mapping и version contracts |
| Остатки/потребность/закупки: src/app/inventory/*, replenishment/*, procurement/*; inventory-import.ts, inventory-publication.ts, replenishment.ts, procurement-drafts.ts; migrations 202611070001, 202611090001, 202611100001, 202611120001, 202611130001 | Catalog UUIDs, publication versioning, warehouse/product snapshots, threshold/manual needs, supplier links and SQL/E2E contracts | **Отложить; позже адаптировать проверенные контракты** | В SIMA нет 1С sync, stock/sales canonical domain, decision engine или procurement state. CP-012 memory parser — лишь технический кусок, не замена |
| Analytics: src/app/analytics/*, src/lib/analytics.ts, supabase/tests/analytics-read.test.sql | Persisted shipment KZT and inventory publication records; numeric formatting/sum | **Отложить до источников M2** | SIMA M3 dashboard отсутствует. Только фактические 1С/ERP inputs, freshness, data-quality и drill-down могут заменить legacy screen |
| AI assistant: src/app/expense-assistant.tsx, src/app/ui/ai-copilot.tsx, src/app/api/assistant/*, src/lib/expense-assistant*.ts, ai-copilot.ts | Server membership checks, per-request consent, OPENAI_API_KEY/provider, untrusted model output correction | **Отложить как необязательный M6** | В SIMA нет внешнего AI provider; future tool gateway не вычисляет финансы и не отправляет заказы. CP-002/provider review и отдельное согласование нужны |
| Tenant/auth/roles/plans: src/lib/supabase/*, src/lib/server/workspace-context.ts, migrations 202610310001–202611060001, member/plan/admin SQL tests | Supabase Auth, org membership/role policies, entitlement RPC, admin lifecycle | **Заменить реализацией SIMA, сохранить проверяемые security properties** | SIMA Alembic 0001–0004 и auth/session/RLS имеют свои tenant/legal entity contracts; не переносить user rows, grants, role map, subscription or audit state |
| File parsing and documents: src/lib/product-import.ts, inventory-import.ts, shipment-export.ts, public/vendor/*, src/app/api/exports/xlsx/route.ts | ExcelJS/SheetJS, pdfjs-dist, mammoth, server export/auth and third-party notice | **Адаптировать только необходимый parser logic; хранение/hosted upload отложить** | SIMA CP-012 CSV/XLSX is read-only in-memory with caller limits and synthetic tests; no upload/storage/domain import. Preserve notices; complete security/operational policy before files |
| UI shell, themes and non-core pages: src/app/ui/*, globals.css, catalog/inventory/procurement/FAQ/profile/tariffs/contact routes | Next/React/Lucide, route links, auth shell | **Заменить целевым UX постепенно; пока сохранить** | SIMA apps/web/app/{page,workspace/*} is only shell and synthetic selector. No feature-complete screen replacement; do not remove old routes in this audit |
| Legacy plan/admin, support pages and docs: src/app/tariffs/*, plan-admin-panel.tsx, contacts, faq; docs/blueprint/*, docs/product-scope.md, docs/replenishment-demand-design.md, docs/staging-deployment.md | Tariff entitlements and admin RPC; docs cross-link prior CP roadmap | **Оставить historical/reference или отложить продуктовую потребность** | SIMA 3.0 R1–M4 не имеет подтверждённой billing/admin/support replacement; старые blueprint pages имеют историческую ценность |
| Test suites, lockfiles and SIMA bootstrap residue in CostPilot: src/lib/*.test.ts, supabase/tests/*, e2e/*, package-lock.json, apps/api/*, .github/workflows/sima-api.yml, docs/blueprint/* | Current UI/domain/schema; duplicate foundation docs and API skeleton in legacy repository | **Сохранить для traceability; не вести параллельно** | В SIMA есть отдельные lock, API, fixtures and Web tests; результат CostPilot migration not yet complete. Test mappings and exact file equivalence are not reviewed for cleanup |

### Кандидаты на удаление и восстановление

**Подтверждённых кандидатов на удаление сейчас нет.** Для всех legacy business components либо отсутствует SIMA replacement, либо оно покрывает только каркас/read-only/parser subset. Даже устаревшие docs, тарифные экраны, SQL migrations, branches и synthetic fixtures сохраняются. Поэтому таблица файлов к отдельному подтверждению удаления пока пуста: нельзя представить exact path вместе с закрытыми consumers, successful parity/security CI и reversible migration как уже доказанные условия. Потенциальная будущая ревизия historical docs/SIMA bootstrap artifacts не является разрешением удалить их.

Перед любым будущим удалением отдельный PR должен перечислить путь, все imports/API/RPC/foreign keys/CI references, ссылку на подтверждённый SIMA replacement, текущие passing checks и план восстановления. Изменение делать малым, отдельным commit/PR; восстановление — git revert <cleanup-commit> и повторный CI; DB data/schema rollback — отдельная versioned migration/restore rehearsal, не Git revert. Этот аудит ничего не удалял.

### GitHub Actions и состояние безопасности

- CostPilot branch exact commit 22174943367aca3104a0e0ede43b4b475792382c: [run 42005121843](https://github.com/Simplkz/CostPilot/actions/runs/42005121843) **FAIL**. Environment setup/local Supabase/migrations, env-template check, TypeScript, unit/import tests и SQL tests прошли; E2E завершился **8 passed / 11 failed**, поэтому production build был skipped. В подтверждённом failure trace workspace-switcher.spec.ts:161 тест ищет label Поставщик, тогда как поле имеет accessible name Название поставщика для поставки; это UI test/selector drift. Это не успешный полный legacy CI и не основание считать SIMA features проверенными.
- SIMA parent code snapshot PR #14 0efa9b6a9dd5d086d3f147535bc1a64d4ec256b1: API [42262769562: PASS](https://github.com/Simplkz/SIM/actions/runs/42262769562), 117/117 synthetic tests + lock/export + migration cycle; Web [42262769615: PASS](https://github.com/Simplkz/SIM/actions/runs/42262769615), TypeScript, Playwright 4/4, production build.
- Исходный M0 docs head PR #15 8045099d222f13dc251f5a4ec48c1b720ddc27e4: Web [42273295862: PASS](https://github.com/Simplkz/SIM/actions/runs/42273295862), TypeScript, Playwright 4/4, production build.
- После расширенного inventory commit PR #15 67b8d81d996d590f8a9194ee176b824230f93f94: Web [42279833489: PASS](https://github.com/Simplkz/SIM/actions/runs/42279833489), TypeScript, Playwright 4/4, production build. API workflow на обоих docs-only commits не запускался; API evidence остаётся привязанным к неизменённому parent #14, не к M0 docs commit.
- M0 PR #15 остаётся open/draft поверх PR #14; mergeability не равна review, независимый reviewer не назначен; no merge/main/deployment.


### SIMA current feature-stack — exact source/API/test inventory

**API source modules** (tree at the M0 parent snapshot): apps/api/src/sima/{audit,auth_api,catalog,catalog_api,config,csv_parser,database_probe,main,middleware,oidc,outbox,sessions,supplier_api,worker,xlsx_parser}.py. App composition is apps/api/src/sima/main.py. The seven Alembic revision files are apps/api/migrations/versions/0001_tenant_identity.py through 0007_supplier_read_api.py; the object inventory is in §4 above.

**HTTP surface in that snapshot:**
- GET /health/live; GET /health/ready.
- POST /v1/auth/challenge; POST /v1/auth/session; GET /v1/auth/session; GET /v1/tenant-context; POST /v1/auth/logout.
- GET /v1/legal-entities; GET /v1/catalog/units; GET /v1/catalog/categories; GET /v1/catalog/products; GET /v1/catalog/products/{product_id}.
- GET /v1/suppliers; GET /v1/suppliers/{supplier_id}; GET /v1/suppliers/{supplier_id}/legal-entities/{legal_entity_id}/offer-versions.
- POST /v1/catalog/products and POST /v1/suppliers are deny-only stubs returning authorization errors; mutation is not CRUD. No sync, KPI, decision, procurement, AI or writeback routes.
- Web files: apps/web/app/page.tsx (/) and apps/web/app/workspace/page.tsx (/workspace), with apps/web/app/workspace/workspace-shell.tsx. It has no actual OIDC browser PKCE flow; its tenant switching is a synthetic demonstration, not an authenticated authorization boundary.

**Test files in the snapshot:** API modules apps/api/tests/test_{audit_outbox,auth_api,catalog_api,catalog_contracts,catalog_values,config,cp001_control_cases,csv_parser,database_probe,health,oidc,schema_contracts,supplier_api,supplier_contracts,tenant_rls,xlsx_parser}.py (16 modules) plus apps/api/tests/fixtures/cp001_control_cases.v1.json; web apps/web/tests/cp009-web.spec.ts (4 synthetic Playwright cases). The verified parent #14 API run totals 117 tests; the Web run covers TypeScript, 4 browser tests and Next build. No actual 1C integration or hosted browser login is exercised.

**SIMA direct runtime dependencies:** apps/api/pyproject.toml pins Alembic 1.20.1, defusedxml 0.7.1, FastAPI 0.161.1, openpyxl 3.1.5, PyJWT[crypto] 2.15.1, psycopg[binary] 3.3.8, SQLAlchemy 2.1.8 and Uvicorn 0.54.0; Python patch is pinned by apps/api/.python-version, transitive/hash lock is apps/api/uv.lock, export is requirements.txt. Web apps/web/package.json pins Next 15.5.28, React 19.3.1, TypeScript 5.9.3 and Playwright 1.64.1; package-lock is committed. CostPilot has a separate Node/NPM lock and cannot share SIMA runtime state without an explicit migration.

## 11. M0 exit criteria — обновлено 2026-11-07

| Критерий | Статус |
|---|---|
| Immutable GitHub snapshots CostPilot main/legacy branch и SIMA #15 зафиксированы | Выполнено; текущие SHA и path deltas указаны выше |
| Source/runtime, routes, migration/table/RLS, formula/control-case, dependency, unit/SQL/E2E и docs inventory | Выполнено на GitHub-tracked snapshot; local disk and DB data excluded explicitly |
| Legacy disposition preserve/adapt/replace/defer per module | Выполнено как decision register; no delete candidates satisfy replacement-and-tests criteria |
| Replacement/parity, migration/rollback and feature-flag plan per behavior | Открыто; M1/M2/M4 contract map required |
| Independent review и решение владельца о PR sequencing/merge | Открыто; PR #15 draft and unmerged |
| CP-001 financial review, CP-002 legal/tax, CP-003/DR evidence | Не выполнено |
| Full G0 | **NOT PASSED**; synthetic-only, real data/pilot/production blocked |
| GitHub Actions on inventory commit 67b8d81d996d590f8a9194ee176b824230f93f94 | Выполнено: Web run 42279833489 PASS — TypeScript, Playwright 4/4, production build; API workflow не запускался на docs-only diff |

