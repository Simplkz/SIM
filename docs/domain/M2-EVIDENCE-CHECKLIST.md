# M2 Evidence Checklist — SIM synthetic core / runtime gate

**Версия:** 1.0 · **Срез:** 2026-11-07  
**Scope:** безопасное подтверждение входных условий read-only адаптера 1С:УТ KZ и 1С:Бухгалтерия KZ.  
**Full G0:** **NOT PASSED**. Этот checklist не является разрешением на подключение или пилот.

Секреты, URL с токенами, выгрузки, клиентские записи и полные конфиденциальные договоры в GitHub/чат не передавать. Достаточно redacted текста, safe document ID/hash и разрешённой ссылки на защищённое хранилище.

## Статусные категории

### SYNTHETIC TESTED

Категория охватывает только локальный simulator, M1 normalization, sync/idempotency/checkpoint/reconciliation, tenant-isolated in-memory state и opt-in test/dev API. Она не доказывает совместимость с 1С, доступность объектов или права в реальной/тестовой базе.

- Feature branch / draft PR: `codex/sim-m2-synthetic-core-20261107` / [PR #26](https://github.com/Simplkz/SIM/pull/26), draft
- Точный кодовый и тестовый SHA: `5e5a6f40d459d4a1029a35714bb9fc2efc99dd90`
- API Actions: [API run 42396756557: PASS](https://github.com/Simplkz/SIM/actions/runs/42396756557); locked dependency/export checks, loopback-only Compose/PostgreSQL, Alembic migration cycle, **200/200 Python tests** — PASS
- Web Actions: [Web run 42396756495: PASS](https://github.com/Simplkz/SIM/actions/runs/42396756495); TypeScript, Playwright **4/4**, production build — PASS
- Результаты: contract, integration, negative-scope and ASGI tests прошли в синтетической GitHub Actions среде.
- Уточнения/ограничения: нет локальной Windows проверки и runtime-теста с 1С; процессные checkpoints/records не сохраняются; CI подтверждает только синтетический код.

### EVIDENCE VERIFIED

На текущем срезе **нет новых доказательств установленной тестовой 1С**. Ранее подтверждённые владельцем governance-ответы остаются записанными в G0 worksheet; они не доказывают техническую конфигурацию среды.

| Факт | Проверенная ссылка/ID и дата | Проверил | Результат/ограничения |
|---|---|---|---|
| Контракт M1 — чистые нормализаторы | Existing GitHub CI evidence in implementation-status | CI | Synthetic contract only |
| Установленные 1С build/configurations | Не предоставлено | — | Нет verified item |
| Изоляция двух тестовых баз | Не предоставлено | — | Нет verified item |
| REST/OData published objects | Не предоставлено | — | Нет verified item |
| Read-only grants + отрицательные проверки записи | Не предоставлено | — | Нет verified item |
| CP-002 / CP-003 evidence | Не предоставлено | — | Открыты |

## UNKNOWN — заполнить отдельно для каждой базы

### База A — 1С:Управление торговлей для Казахстана

- Синтетическая метка базы (без hostname/секретов):
- Точное название конфигурации:
- Релиз/версия конфигурации:
- Платформа: точная версия и build:
- Локализация:
- Активные расширения/кастомизации:
- Дата и способ проверки версии:
- Ответственный администратор и безопасный ID подтверждения:
- Версия-specific ссылка/ID совместимости:
- Регионы размещения базы и сетевой изоляции:
- Процедура reset/cleanup synthetic fixtures:

### База B — 1С:Бухгалтерия для Казахстана

- Синтетическая метка базы (без hostname/секретов):
- Точное название конфигурации:
- Релиз/версия конфигурации:
- Платформа: точная версия и build:
- Локализация:
- Активные расширения/кастомизации:
- Дата и способ проверки версии:
- Ответственный администратор и безопасный ID подтверждения:
- Версия-specific ссылка/ID совместимости:
- Регионы размещения базы и сетевой изоляции:
- Процедура reset/cleanup synthetic fixtures:

Не подменять фактические версии публичными релизными примерами 3.4.5.21 / 3.0.75.1.

## UNKNOWN — REST/OData allowlist по каждой точной версии

Для каждого endpoint/resource заполнить одну строку:

| Поле | Значение |
|---|---|
| Конфигурация и версия | |
| Платформа/build | |
| Interface/version | |
| Object/register resource name (exact, version-specific) | |
| Methods enabled | |
| Methods denied | |
| Fields and source semantics | |
| Tenant/legal entity scope | |
| Product/warehouse/reference IDs | |
| Status, unit, revision, cursor semantics | |
| Completeness/tombstone semantics | |
| Vendor/admin evidence ID and date | |

Object name, resource path и method остаются **Unknown**, пока их не подтвердит администратор или версия-specific первичный источник. Не придумывать русские имена объектов, OData пути, регистры или методы.

## UNKNOWN — least-privilege grants and negative tests

Указать только safe role/principal label, не логин/токен/пароль:

- Принципал для Базы A:
- Grant/export safe reference:
- Позитивное чтение перечисленных объектов:
- Попытка create: ожидаемый deny / фактический результат / дата:
- Попытка update: ожидаемый deny / фактический результат / дата:
- Попытка delete: ожидаемый deny / фактический результат / дата:
- Проверка, что ошибочный запрос не изменил fixtures:
- Те же пункты для Базы B:
- Исполнитель и независимый свидетель:

HTTP 403/405 сам по себе недостаточен без доказательства, что запрос дошёл до нужной конфигурации и объект не был изменён. Сохранять только redacted результат.

## BLOCKED — CP-002 и CP-003

### CP-002 — право и обработка данных

- Юрист РК: назначен / не назначен:
- Дата и safe reference датированного вывода:
- Допустимая цель и минимальный состав полей:
- Допустимые data processors / subprocessors / регионы:
- Передача между странами:
- Retention, удаление и backup semantics:
- Incident/access/support ограничения:
- Открытые вопросы и ограничения:
- Audit retention остаётся Unknown до вывода юриста.

### CP-003 — инфраструктура и recovery

- Сопоставимые предложения поставщиков и дата:
- Выбранные provider/product tiers:
- Primary, backup, logs, support regions:
- SLA, support, DPA/subprocessors, стоимость:
- Backup/PITR и экспорт/миграция:
- Дата synthetic restore rehearsal:
- Измеренные RPO/RTO, integrity checks и witness:
- Открытые решения:

Не обещать RPO/RTO до изолированной restore rehearsal и не выводить регионы из расположения CI runner.

## BLOCKED — M2 Runtime Entry

Runtime adapter не начинать, пока не подтверждены:
1. Точные platform/configuration builds и совместимость обеих баз.
2. Две изолированные synthetic базы и cleanup-процедура.
3. Version-specific allowlist объектов/методов и field semantics.
4. Least-privilege read grants и отрицательные create/update/delete tests.
5. Необходимые CP-002/CP-003 решения.
6. Отдельное разрешение владельца на следующий bounded этап.

## Фиксация обновления

Каждое обновление указывает автора/роль, дату, safe evidence IDs, проверенные пункты и оставшиеся ограничения. Все неподтверждённые поля остаются **Unknown**. Full G0 остаётся **NOT PASSED**, пока владелец не зафиксирует отдельную датированную G0 запись на основании полного набора доказательств.
