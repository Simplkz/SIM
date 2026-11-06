# SIMA 3.0 — запись baseline и первичный аудит M0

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

Аудит выполнен по GitHub tree SHA `0efa9b6a9dd5d086d3f147535bc1a64d4ec256b1` (95 файлов) — head ветки `codex/sima-cp012-xlsx-parser-20261106`, PR [#14](https://github.com/Simplkz/SIMA/pull/14). PR #14 открыт как draft и основан на ветке `codex/sima-cp012-csv-parser-20261106`; слияния не выполнялись. Ветки CP-009…CP-012 образуют незавершённую последовательность изменений. Ветка `main` на момент аудита содержит только короткий README, поэтому текущий проверяемый каркас живёт в feature-PR, а не в main.

На head #14 GitHub Actions завершились успешно:

- API run [42262769562](https://github.com/Simplkz/SIMA/actions/runs/42262769562) — lock/export, миграционный цикл, readiness и 117/117 синтетических тестов.
- Web run [42262769615](https://github.com/Simplkz/SIMA/actions/runs/42262769615) — TypeScript, Playwright 4/4 и production build.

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
