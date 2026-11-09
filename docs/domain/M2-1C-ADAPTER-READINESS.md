# M2 — readiness checklist for Kazakhstan 1C read adapters (УТ + Бухгалтерия)

> **Brand note (2026-11-07):** current product name is SIM. `SIMA 3.0` below is the historical name of the owner-approved Master TZ baseline.

**Status:** preparation only; M2 adapter is NOT STARTED.  
**Branch:** `codex/sima-3.0-m2-1c-readiness-20261107`, stacked on the unmerged M1-2 draft PR.  
**Baseline:** Master TZ v1.0 (originally titled SIMA 3.0) and owner-approved synthetic M1 read contract.  
**Data boundary:** no live 1C, real/customer exports, credentials, uploads, hosted processing, persistence or synchronisation. Full G0 remains **NOT PASSED**.

This is an evidence/intake worksheet. Blank cells mean **unknown**, never a default. Fill only from version-specific vendor documentation or a named technical owner. Do not commit secrets or actual business records to GitHub.

## 1. Gate summary

| Gate | Current status | Evidence needed before M2 implementation |
|---|---|---|
| M1 logical contract | Synthetic baseline approved; pure normalizers and contract tests exist | Review M1-2 contract/test result; no runtime authorization implied |
| Exact 1C:УТ source | Public test target selected; installed build **Unknown** | Target 3.4.5.21; actual configuration/platform/localization/extensions must be read from the isolated test infobase |
| Technical owner and test instance | Owner designated; test instance **not confirmed** | Simplkz is accountable coordinator; 1C implementer/partner and isolated synthetic pair must be identified/provisioned |
| Source interface and objects | REST/OData selected as test baseline; target support and read-only behavior **unverified** | Confirm the platform/configuration pair, published object list, least-privilege grants, and negative write tests |
| CP-002 legal/data review | **Open** | Dated Kazakhstan legal/privacy review, purpose, data classes, region, processors, retention and deletion |
| CP-003 infrastructure/DR | **Open** | Provider/region decision, security controls, backup/restore evidence and approved/achieved RPO/RTO |
| G0 | **NOT PASSED** | Owner decision backed by the full evidence register; no real data or pilot before closure |

A green software test cannot close legal, infrastructure, data-owner, or G0 gates.

### Owner-provided facts versus environment evidence (checked 2026-11-07)

| Topic | Actually provided by the owner | What it establishes | What remains unverified |
|---|---|---|---|
| 1C environment responsibility | “1С-среда: владелец/администратор”; the project owner also designated Simplkz as accountable integration coordinator | Responsibility is assigned to the project owner/coordinator | No named installed infobase, server, license, access evidence, or proof of 1C administrator/implementer qualification was supplied |
| Configuration releases | No installed UT KZ or Accounting KZ release was reported | Publicly researched examples may be used as proposed synthetic targets only | UT KZ 3.4.5.21 and Accounting KZ 3.0.75.1 are not confirmed installed versions; pair compatibility is unverified |
| Platform/runtime builds | No exact platform version/build was supplied | Nothing about installed runtime compatibility | Platform/build for both target bases remains **Unknown** |
| REST/OData surface | REST/OData was selected as a candidate synthetic-test baseline from public platform documentation | It is a proposed interface to investigate | No exact endpoint, release-specific support evidence, published-object list, object methods, or configured exposure was supplied |
| Read-only rights | No test principal, role/grant export, or negative write-test result was supplied | No actual grant or access control has been demonstrated | Least-privilege setup and denial of create/update/delete operations remain **unverified** |
| Isolated test bases | The owner identified their responsibility as owner/administrator | A responsible coordinator is identified | Provisioning, access, isolation, region, refresh/reset process, and synthetic fixture cleanup are not confirmed |

Treat the owner’s role statement as an assignment of responsibility, not proof that a test environment exists or is accessible. Do not convert the proposed release examples or REST/OData baseline into an installed-system fact. M2 runtime remains **NOT STARTED**.


## 2. Source-system facts and public release evidence

| Fact | Current value / evidence |
|---|---|
| 1C:УТ KZ target configuration | **Proposed synthetic test baseline: 3.4.5.21 (public release 2026-07-09); not an installed client build** |
| 1C:Бухгалтерия KZ target configuration | **Proposed synthetic test baseline: 3.0.75.1 (ITS publication 2026-10-14); not an installed client build** |
| Public historical lines | UT KZ: editions 2.2, 3.0, 3.1, 3.2, 3.4. Accounting KZ: editions 2.0, 3.0. See chronology below; this is not every maintenance build. |
| Exact installed platform/runtime build | **Unknown; read from each test infobase after pair compatibility is confirmed** |
| Country localization and enabled modules | **Unknown until test bases are installed/inspected** |
| Extensions, customizations and modified objects | **Unknown** |
| Real isolated test environment | **Not yet created/access-confirmed**; target specification below |
| Interface for first synthetic read test | **Selected baseline: standard platform REST/OData with read-only principal + published-object allowlist**; target-specific support and write-denial not tested yet |
| Least-privilege account and object grants | **Not created; must be verified in each test infobase** |
| Network path, region, processors/subprocessors | **Unknown; CP-002/003 open** |
| Source timezone and clock-skew behavior | **Unknown** |

**Источники и границы проверки (проверено 2026-11-07):** [1С:УТ KZ редакция 3.0, 2011](https://1c.kz/news/detail/88843/); [1С:УТ KZ редакция 3.4, выпущена в 2019, переход с 3.2.3.18 и минимум платформы 8.3.8.2197 для перехода](https://1c.kz/news/detail/129595/); [список редакций УТ в материалах 1С:ИТС](https://its.1c.kz/section/info/usefull); [официальное прекращение поддержки редакции 2.2 с 2024 года](https://1c.kz/news/detail/162107/); [публичный релиз УТ 3.4.5.21 от 2026-07-09](https://1c.kz/kz/news/detail/175179/); [новость 1С:ИТС о Бухгалтерии 3.0.75.1, опубликованная 2026-10-14](https://its.1c.kz/news/news/list); [выпуск Бухгалтерии 3.0 в 2014 году: версия 3.0.1, требования платформы при переходе](https://1c.kz/news/detail/89539/). Публичные источники дают контрольные точки редакций и отдельные релизы, но не гарантируют исчерпывающую историю всех патчей/builds; подписная страница releases.1c.ru может содержать более полный список для зарегистрированных пользователей. Указанные ниже номера конфигурации — публичные релизные примеры, не подтверждённые версии конкретной установки SIM-клиента.


### История редакций и проверенные публичные релизные контрольные точки

| Конфигурация | Проверенные редакции / ранние контрольные точки | Публичный релиз, подтверждённый не позднее 2026-11-07 | Статус для SIM |
|---|---|---|---|
| 1С:Управление торговлей для Казахстана | Ред. 2.2; 3.0 (выпуск 2011); ветка ред. 3 с вариантами 3.1 и 3.2 (публично перечислены в 2018); ред. 3.4 (выпуск 2019) | 3.4.5.21 от 2026-07-09 | Предлагаемый первый тестовый baseline — ред. 3.4.5.21. Ред. 2.2 снята с поддержки с 2024-01-01; ред. 3.0/3.2 были сняты ранее. Не объявлять их поддерживаемыми целями SIM. |
| 1С:Бухгалтерия для Казахстана | Ред. 2.0; ред. 3.0 (выпуск 2014-12-22; первый опубликованный релиз указан как 3.0.1) | 3.0.75.1, публикация в 1С:ИТС 2026-10-14 | Предлагаемый первый тестовый baseline — ред. 3.0.75.1. Точную совместимость этой пары с выбранной платформой, конфигурацией УТ и правилами обмена надо подтвердить у поставщика/в изолированном тесте. |

**Не заявляется полный перечень каждого промежуточного релиза/build.** Публичная лента — выборочная новостная фиксация, а закрытый каталог обновлений требует учётной записи сопровождения. Для каждой реальной целевой базы перед адаптером нужно снять точные свойства конфигурации, номер платформы, локализацию, расширения и дату снимка непосредственно из изолированной среды и приложить безопасный скрин/текст версии без данных организации. Старые версии включены в аудит совместимости, а не обещаны к поддержке.

### Обмен между УТ и Бухгалтерией: границы и рекомендация

Официальные материалы подтверждают встроенную синхронизацию конфигураций: УТ 2.2.16 и Бухгалтерия 3.0.12 поддерживали двусторонний обмен; руководство для УТ 3.1 и 3.2 содержит раздел синхронизации с Бухгалтерией; для УТ 3.4.5.16 и Бухгалтерии 3.0.68.1 публиковались правила обмена. Это подтверждает наличие vendor-managed exchange для конкретных пар/релизов, но не доказывает поддержку произвольной пары 3.4.5.21 + 3.0.75.1 и не означает, что SIM уже подключена. См. [пример обмена для 2.2.16/3.0.12](https://1c.kz/news/detail/92280/), [руководство УТ 3.1](https://its.1c.kz/db/ut31kz/content/169/hdoc), [руководство УТ 3.2](https://its.1c.kz/db/ut32kz/content/289/hdoc), [публикацию правил для конкретной пары 3.4.5.16/3.0.68.1](https://1c.kz/news/detail/172036/).

**Решение для SIM (предлагаемый baseline):** подключать обе конфигурации как два отдельных read-only источника, а не считать их штатную двустороннюю синхронизацию источником для SIM. УТ — предполагаемый источник операционной номенклатуры, складов, физического остатка, продаж и возвратов; Бухгалтерия — отдельный источник бухгалтерских документов/статусов, только после явного перечня полей и CP-002 review. Не суммировать и не объединять совпадающие записи по наименованию/SKU/коду; tenant, source instance и legal entity задаются trusted registration/mappings. Сначала сравнить/показать расхождения. Не делать writeback и не запускать обмен УТ↔Бухгалтерия автоматически.

**Выбранный интерфейс для первого синтетического внешнего read test:** стандартный REST/OData интерфейс платформы 1С, только с отдельным read-only пользователем, минимально опубликованными объектами, сетевым allowlist и проверкой методов на отказ записи. У 1С OData поддерживает не только чтение, поэтому само название интерфейса не гарантирует read-only; ограничения роли и опубликованной поверхности обязательны. Не включать произвольные HTTP-сервисы или прямой SQL в baseline. Подтверждение через фактическую тестовую базу и точные платформенные релизы ещё требуется. Официально: [описание REST/OData платформы](https://v8.1c.ru/platforma/rest-interfeys/) и [документация 1С:ИТС о том, что OData допускает изменение данных](https://its.1c.kz/db/content/edtdoc/src/topics/t000419.html).

### Тестовый контур — выбранная спецификация, доступность не доказана

Целевой изолированный стенд: две отдельные пустые информационные базы, без копирования продуктивных баз и без клиентских данных; одна на УТ KZ 3.4.5.21, вторая на Бухгалтерии KZ 3.0.75.1; platform/runtime релизы выбрать и зафиксировать с официальной таблицей совместимости обеих конфигураций до установки; подключить только synthetic fixture и отдельного read-only пользователя для каждой базы. Официальная демонстрационная база УТ доступна как вариант изучения по [demo.1c.kz/trade](https://demo.1c.kz/trade/), но она не является подтверждением наличия изолированного парного стенда с Бухгалтерией. На дату записи у проекта нет подтверждённых доступа, лицензии, адресов/региона, владельца базы, процедуры пересоздания или подтверждения версии. Поэтому **стенд выбран как целевое требование, но его фактическое создание/доступность НЕ ПОДТВЕРЖДЕНЫ; M2 runtime work не начинать**.

### Технический владелец

По прямому поручению владельца проекта от 2026-11-07 назначен **Simplkz** (владелец репозитория) accountable technical owner и координатор 1С-интеграции. Это назначение фиксирует ответственность за решение/эскалацию, но не подтверждает квалификацию сертифицированного 1С-разработчика, доступ к конфигураторам или способность самостоятельно администрировать тестовый сервер. Перед запуском runtime тестов нужно дополнительно назначить исполнителя/партнёра 1С либо документально подтвердить компетенции владельца; CP-002 специалистами это назначение не заменяется.


## 3. Per-domain source mapping worksheet

| Fact | Owner / evidence | Value |
|---|---|---|
| 1C:УТ Kazakhstan configuration name and exact release/build | Vendor/technical owner; dated evidence | **Unknown** |
| Platform/runtime version and deployment model | Technical owner; version-specific source | **Unknown** |
| Country localization and enabled accounting/warehouse modules | Technical owner | **Unknown** |
| Extensions, customizations and modified objects | Technical owner/configuration comparison | **Unknown** |
| Test environment owner, refresh/isolation policy and synthetic fixture reset | Technical owner | **Unknown** |
| Supported read interface(s), version and lifecycle/support status | Official documentation for the exact release | **Unknown** |
| Least-privilege read-only principal and granted object scope | Security/technical owner | **Unknown** |
| Network path, hosting region and any processors/subprocessors | CP-002/003 evidence | **Unknown** |
| Source clock, timezone and clock-skew behavior | Technical owner | **Unknown** |

Do not assume OData, HTTP services, direct SQL, exchange plans, scheduled exports, or a particular 1C release. Select a mechanism only after verifying support for the exact deployment and threat model.

## 3. Per-domain source mapping worksheet

Complete one row for each actual source object and each legal-entity variant. Keep source IDs scoped by trusted tenant + source instance + object type. No source code, SKU, name, or warehouse code is identity.

| Contract type | Exact 1C object/register and version reference | Source identity fields | Legal entity / warehouse / product links | Status mapping | Unit mapping | Revision / deletion semantics | Evidence owner |
|---|---|---|---|---|---|---|---|
| Nomenclature (`product`) | **Unknown** | **Unknown** | **Unknown** | **Unknown** | **Unknown** | **Unknown** | **Unassigned** |
| Warehouse (`warehouse`) | **Unknown** | **Unknown** | **Unknown** | **Unknown** | n/a | **Unknown** | **Unassigned** |
| Balances (`inventory_balance`) | **Unknown** | **Unknown** | **Unknown** | n/a | **Unknown** | **Unknown** | **Unassigned** |
| Sales (`sale_line`) | **Unknown** | **Unknown** | **Unknown** | **Unknown** | **Unknown** | **Unknown** | **Unassigned** |
| Returns (`return_line`) | **Unknown** | **Unknown** | **Unknown** | **Unknown** | **Unknown** | **Unknown** | **Unassigned** |

For each mapping, attach a version-specific documentation citation or a synthetic test case. If the source cannot provide an explicit relationship or an unambiguous status mapping, mark it unresolved and do not project that row as canonical.

### Required balance semantics

Document the exact register and its grain: balance dimensions, legal entity, warehouse, product, unit, register/balance kind, and source as-of timestamp. Specify how the source asserts complete scope. Missing rows, omitted measures, partial extracts, and unknown scope must not be converted to zero or interpreted as deletion. Preserve physical, reserved and unavailable measures separately; do not introduce available-stock arithmetic.

### Required event semantics

For sales and returns, document source document and line IDs, business date, explicit posting/status lifecycle, correction/cancellation behavior, quantity and unit. A sale is eligible only under the explicitly approved posted-state mapping. Returns remain separate events; never infer returns from negative sales. When a return references an original sale, resolve it within the same trusted source instance, tenant and legal entity.

## 4. Tenant and legal-entity mapping evidence

Before any adapter code, prepare synthetic mappings with explicit owners and prove each mapping is scoped to one source instance:

| Mapping | Required evidence | Current status |
|---|---|---|
| 1C source instance → SIM tenant | Approved source registration and owner | **Unknown** |
| Source legal entity → SIM legal entity | Explicit mapping and authorization owner | **Unknown** |
| Source product → SIM product | Explicit source identity and authorized entity scope; no SKU/name matching | **Unknown** |
| Source warehouse → SIM warehouse | Explicit source identity, legal-entity scope and timezone evidence | **Unknown** |
| Return source reference → original sale | Same-source, same-tenant and same-legal-entity proof | **Unknown** |

Negative acceptance cases must include unknown source instance; tenant A referencing tenant B product/warehouse/sale; same-tenant but unauthorized legal entity; product/warehouse belonging to different entities; ambiguous duplicate mapping; and a foreign original-sale reference. All rejected errors remain content-free.

## 5. Versions, replay, consistency and freshness

Record evidence for each source object separately; do not infer common semantics across 1C registers or document types.

| Question | Required resolution | Current status |
|---|---|---|
| Is there a stable source revision/sequence? Is its order officially defined? | Exact source field and documented ordering, or explicit unresolved stop | **Unknown** |
| How is incremental extraction resumed? | Documented cursor/window and inclusive/exclusive boundary | **Unknown** |
| What defines a repeated delivery? | Stable source identity/revision and content-conflict behavior | **Unknown** |
| Are tombstones/archives explicit? | Exact status/event and effective time | **Unknown** |
| Can paging or extraction observe a mixed-time snapshot? | Transaction/consistency guarantee and reconciliation plan | **Unknown** |
| What is the per-domain freshness threshold? | Approved threshold, clock source and skew tolerance | **Unknown** |
| How are gaps, duplicates, corrections and out-of-order records reconciled? | Synthetic scenarios and operator-visible quality states | **Unknown** |

Until evidence and a decision are recorded, keep revision ordering unresolved, freshness unknown, and current-version selection disabled. Do not use lexicographic version ordering or last-write-wins.

## 6. Evidence package (no secrets or real records)

For a future M2 proposal, collect only safe references and synthetic artifacts:

1. Versioned official 1C documentation links and access dates for the exact release/interface.
2. A sanitized object/register schema description reviewed for personal, commercial and confidential fields; no production payload.
3. Synthetic export vectors for all five contract types, including each status, unit, legal-entity mapping, missing field, correction and rejection case.
4. A traceable mapping register with owner, reviewer, source version, decision date and unresolved items.
5. A least-privilege access review and test-instance isolation/cleanup procedure; credentials stay in an approved secret manager, never in repository or chat.
6. CP-002 and CP-003 evidence register references; do not copy legal conclusions into code as assumptions.



### Exact owner evidence still required before M2 runtime work

Provide sanitized metadata or safe vendor references only; do not upload credentials, customer/business exports, production screenshots, or unredacted confidential configuration:

1. **Installed configuration and platform, separately for each base:** exact UT KZ and Accounting KZ release/build; exact 1C platform/runtime build; localization; enabled modules; extensions/customizations; dated source of each value. If not installed, state **not provisioned**.
2. **Compatibility:** vendor-supported platform/configuration pair evidence for the exact proposed or actually installed versions; clarify whether any native UT↔Accounting exchange is relevant. Do not infer compatibility from edition numbers alone.
3. **Test environment:** confirmation that two separate empty synthetic infobases exist or a target date/owner to provision them; region/deployment model, license/access status, isolation boundary, refresh/reset and cleanup procedure. Keep endpoint credentials and other secrets in an approved secret manager, never in GitHub or chat.
4. **REST/OData surface per exact release:** official support/lifecycle reference; sanitized metadata/object list for the five M1 contract types; which methods are exposed; paging, revisions, timestamps, units and status fields. No source data payload is needed.
5. **Read-only enforcement per base:** sanitized role/grant matrix and published-object permissions for the dedicated principal; synthetic test outcomes showing allowed reads and denied create/update/delete operations. Do not provide passwords, tokens, or cookie material.
6. **Five source mappings:** object/register names and version references for nomenclature, warehouses, balances, sales, and returns; explicit tenant/source-instance/legal-entity/product/warehouse/sale links; status/unit/revision/cursor/tombstone and snapshot-completeness semantics. Mark unsupported fields **Unknown**.
7. **Open operational gates:** CP-002 legal/privacy/retention review and CP-003 hosting/region/security/restore evidence, plus the named 1C implementer or safe evidence of relevant capability. Keep these open until supported by dated evidence.

## 7. M2 entry criteria and acceptance plan

M2 implementation remains blocked until all of these are evidenced and approved:

- Exact 1C:УТ Kazakhstan release/build, extensions, supported interface and technical owner.
- Isolated synthetic test instance with a documented read-only principal.
- Version-specific mappings for all five contract types, including explicit entity/warehouse/product/sale links.
- Documented revision, cursor, tombstone, snapshot completeness and freshness semantics—or an explicit product decision to defer a domain.
- CP-002 legal/privacy review and CP-003 hosting/security/DR decisions sufficient for the proposed processing path.
- Approved negative tests and test-data reset/cleanup ownership.

Once admitted, the M2 proposal should begin with an adapter behind a source-neutral protocol and synthetic fixture. Acceptance must cover read-only grants, tenant/entity isolation, replay and conflict detection, partial extraction, stale/unknown age, corrections and safe shutdown. It must not write back to 1C, calculate finance/taxes, derive available stock, infer demand, or trigger orders. Operational persistence and raw-payload retention require separate CP-002/003 approval.

## 8. Rollback and stop procedure

This worksheet has no runtime or database effect. If an eventual adapter fails validation, disable its feature/configuration gate, stop scheduled reads, retain only the minimum approved diagnostic metadata, and reconcile synthetic test state. Do not delete or mutate source-system data. Any persistence schema, retention, or replay rollback requires a separate reviewed migration and recovery plan before implementation.

## 9. Decision record

| Decision | Status | Decision owner | Evidence/date |
|---|---|---|---|
| Exact 1C:УТ KZ release and configuration | Public target baseline selected; installed build unknown | Simplkz (accountable technical owner, designated by owner) + 1C implementer to be identified | Official release evidence reviewed 2026-11-07; target pair not runtime-tested |
| Interface and permitted source objects | OData read-only test baseline selected; actual methods/grants unverified | Simplkz + 1C implementer to be identified | Platform docs; read-only denial test still required |
| CP-002 legal/data processing | Open | Project owner; qualified reviewer not yet recorded | — |
| CP-003 hosting, security and recovery | Open | Project owner; infrastructure proposal absent | — |
| Permission to begin M2 implementation | **Not granted by this worksheet** | Project owner after entry criteria | Pair compatibility, test access, CP-002/003 and source contracts remain open |

**Current status:** M2 readiness preparation only. Historical release evidence, baseline choices and owner assignment do not prove an installed environment or approve runtime integration. No adapter or 1C connection exists. No customer data is permitted. Full G0 remains **NOT PASSED**.
