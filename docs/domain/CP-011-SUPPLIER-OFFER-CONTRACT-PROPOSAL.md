# CP-011 — Поставщики и предложения: доменный контракт

> **Обновление бренда (2026-11-07):** текущий продукт — SIM. Текст подготовлен до переименования; ветки, роли и технические идентификаторы ниже сохраняют исходные значения.

**Статус:** technical defaults подтверждены владельцем 2026-11-06; synthetic-only migration and SQL/API-boundary tests implemented on the CP-011 feature branch. HTTP API/UI and supplier read/write grants remain disabled.  
**Основание:** следующий этап плана SIM после CP-010. CP-010 находится в draft PR #6 и остаётся synthetic-only. Полный G0 не пройден; реальные данные и пилот заблокированы.  
**Правило доступа:** CP-007 для каталога остаётся read-only; владелец подтвердил отдельную CP-011 матрицу чтения 2026-11-06 (см. §7). Это решение не включает grants или API: поставщики и коммерческие предложения по-прежнему недоступны `sima_app`/worker до отдельной реализации и проверки.

## 1. Цель и границы

Согласовать безопасную модель справочника контрагентов и версионируемых ценовых предложений поставщика, чтобы следующие этапы могли построить импорт, сравнение условий и закупочный проект без потери исходных условий.

В этом контракте нет:

- создания/отправки заказов, выбора «лучшего» предложения или автоматического пополнения;
- пересчёта валют, налогов, скидок, стоимости доставки, себестоимости или маржи;
- чтения реальных счетов, контактов, БИН/ИИН и банковских реквизитов;
- supplier HTTP routes/UI, read/write grants и новых ролей. Synthetic-only migration `0006_supplier_offers` и SQL contracts добавлены.

На данном шаге разрешены только документация и синтетические тестовые примеры.

## 2. Утверждённые доменные записи

### 2.1 Карточка поставщика

Карточка принадлежит tenant и имеет стабильный ID. Предлагаемые базовые поля: отображаемое и юридическое наименование, страна регистрации, статус архивации, даты создания/изменения. Регистрационный идентификатор — отдельная типизированная необязательная запись с указанием страны и вида идентификатора.

**Подтверждённый default:** не устанавливать уникальность по одному полю «БИН» и не требовать БИН для иностранного поставщика. Состав идентификаторов, основания хранения, маскирование и уникальность подтверждаются специалистом по праву РК до реальных данных. Контакты — отдельный минимальный блок, не включаемый в обычные логи.

### 2.2 Связь поставщика с юридическим лицом клиента

Один tenant может содержать несколько legal entities, а один контрагент может участвовать в операциях каждой из них. Чтобы не смешивать разные договорные отношения, предлагается tenant-level карточка поставщика и отдельная связь «поставщик — legal entity» для реквизитов отношений и условий работы.

Каждая связь проверяется составным FK в пределах одного tenant. Клиентское тело запроса не задаёт tenant; сервер определяет tenant из подтверждённого membership, а выбранное legal entity отдельно проверяет в том же tenant.

**Подтверждено владельцем:** карточка общая на tenant, а связь и коммерческое предложение обязательны для конкретного legal entity; предложения и контакты не смешиваются между юрлицами.

### 2.3 Сопоставление кода поставщика с товаром

Связь сопоставляет поставщика (или его связь с legal entity), внешний SKU поставщика и товар SIM. Внешний SKU не является ID товара. Одинаковый SKU у разных поставщиков допустим; разные SKU могут указывать на один товар. Сопоставление делается человеком либо предлагается как кандидат с явным подтверждением, но никогда не создаёт товар автоматически.

**Подтверждено владельцем:** сохранять исходный SKU, включая нули и регистр; повторения разрешены, неоднозначность требует ручного разбора, автоматический merge запрещён.

### 2.4 Версия предложения

Предложение хранится как неизменяемая версия для пары «связь поставщика — сопоставление товара». Новая цена или условие создают следующую версию; предыдущую не переписывают. Нужны происхождение и даты: когда предложение получено, начало/окончание действия, источник и actor подтверждения.

Каждая версия сохраняет точные исходные значения:

- цену как decimal, код валюты и явную ценовую базу;
- ссылку на контролируемую упаковку CP-010 либо базовую единицу товара;
- количество базовых единиц упаковки на момент получения предложения, если база — упаковка;
- указанные поставщиком MOQ и кратность, каждое с собственной единицей измерения;
- заявленный срок поставки и явную единицу/тип дней;
- скидки не включать в схему или расчёты CP-011; для них потребуется отдельное решение;
- Incoterms (код/редакция/место) и условия оплаты — только когда они указаны источником.

Валюта проверяется по контролируемому справочнику кодов; сама цена не конвертируется. Если база цены, скидка, единица MOQ или срок поставки неизвестны/неоднозначны, их нельзя подменять нулём или догадкой: предложение показывается как неполное и не участвует в сравнении. Формула сравнения и нормализация цен относятся к CP-014–016 и здесь не утверждаются.

**Подтверждено владельцем:** сохранять снимок базовой единицы и точного количества упаковки в каждой неизменяемой версии, чтобы правка каталога не переписывала старую котировку. Отдельный GTIN упаковки не предполагается текущей схемой CP-010.

### 2.5 Актуальность и происхождение

Не заменять котировку «последним значением» без истории. Хранить дату получения и исходный интервал действия; показывать состояния «действует», «ещё не действует», «истекло» только из заполненных дат. Если источник не указывает срок, показывать «срок не указан», а не бессрочную действительность.

Исходный файл/письмо не хранить до утверждения CP-002 и требований безопасной загрузки CP-012. До этого допустимы только синтетические структурированные данные и безопасная ссылка на синтетический источник.

## 3. Изоляция и доступ

- Все карточки, связи и версии tenant-scoped; ссылки на supplier, legal entity, product и package используют составные tenant FK и RLS.
- Отсутствующая сессия/membership и подмена tenant закрываются на сервере и в БД. Чужая и неизвестная запись не различаются наружу.
- У поставщиков есть контакты и коммерческие цены; доступ к этим полям нельзя выводить из права читать каталог.
- Матрица чтения CP-011 подтверждена владельцем (см. §7), но приложение пока не получает grants и supplier endpoints не создаются. Все изменения данных остаются запрещены; новые роли не добавляются.
- Аудитируемая запись в будущем должна фиксировать actor, tenant, субъект, версию и тип действия через CP-008 в одной транзакции; сами реквизиты и текст документов в audit/outbox не копировать.

## 4. Синтетические проверки и результат CI

Будущий CP-011 код должен проверить: tenant A не читает поставщика/связь/цену tenant B; связь на legal entity или товар другого tenant отвергается; SKU сохраняет нули и может совпадать у разных поставщиков; цена без валюты/базы и MOQ без единицы отвергаются либо явно неполны; повтор загрузки источника не создаёт дубль; версия не меняет старую котировку; истёкшая версия не выдаётся за действующую; приложение без grant не может писать; audit/outbox и доменная запись откатываются вместе; все фикстуры синтетические и очищаются при ошибке.

## 5. Подтверждённый контракт и оставшиеся ограничения

Владелец подтвердил CP-011 technical defaults 2026-11-06. Они реализованы только как синтетическая схема и SQL-контракты в `0006_supplier_offers`. Код не выдаёт supplier records и предложения приложению.

Подтверждены: одна карточка поставщика на tenant; связь и предложения отдельно для каждого legal entity; необязательные типизированные идентификаторы без уникальности до правовой проверки; точное исходное значение SKU без потери нулей и регистра и ручное разрешение неоднозначности; неизменяемые версии цены с Decimal и явной валютой/базой; снимок упаковки; точные MOQ и кратность с отдельной единицей; календарный/рабочий срок; Incoterms code/edition/place; payment terms только как исходный текст; хранение периода действия без автоподстановки и без рейтинга/автовыбора. Скидки не входят в схему CP-011.

Проверено в GitHub Actions на head `1614f11621c0bf1a4b2b2ae08f458daad44f0560`:

- API [42171412623: PASS](https://github.com/Simplkz/SIM/actions/runs/42171412623) — миграционный цикл и 69/69 unit/API/SQL tests.
- Web [42171412534: PASS](https://github.com/Simplkz/SIM/actions/runs/42171412534) — TypeScript, Playwright 4/4, production build.

Матрица чтения базовой карточки, идентификаторов и цен подтверждена владельцем и записана в §7; runtime grants, endpoints и все записи остаются выключены. Открыты: юридическая допустимость видов идентификаторов, оснований обработки, retention/deletion и региона по CP-002; CP-012 technical baseline was approved by the owner on 2026-11-06; parser and benchmarked caps remain unimplemented, and hosted/persistent storage stays gated by CP-002/003. Источник для ISO 4217 выбран — SIX; dataset pinning, terms review and runtime validation are not implemented (код пока проверяется только по формату трёх заглавных букв). До закрытия остаются только синтетические данные. Полный G0 остаётся NOT PASSED; реальные документы, данные, пилот и production заблокированы.

## 6. Подтверждение владельца — 2026-11-06

Владелец ответил «Подтверждаю рекомендации». Одобренные technical defaults выше являются основанием для migration `0006_supplier_offers` и synthetic CI contracts, но не назначают read/write полномочия, не закрывают CP-002/G0 и не разрешают реальные данные.

## 7. CP-011 access matrix confirmed by owner — 2026-11-06

The owner confirmed the following conservative access matrix. This records policy only: no table grants, HTTP endpoints, UI or permission-assignment procedure are enabled by this decision. No human application roles are introduced; the current model uses verified tenant membership and legal-entity scopes.

| Data/action | Verified tenant member | Member scoped to linked legal entity | sima_app | sima_worker | sima_migrator |
| --- | --- | --- | --- | --- | --- |
| Basic supplier card (display/legal name, registered country, archive state) | Read within own tenant | Read within own tenant | No direct table grant; any future read must use server-verified tenant context | No direct access | Schema migration only; not a business-data identity |
| Supplier-to-legal-entity relationship | No | Read only for the member's active scope | No direct table grant | No direct access | Schema migration only |
| Supplier identifiers | Denied until CP-002 approves types, purposes, basis, retention and handling; after that, only for an unambiguous linked-entity scope | Same restriction; scope must match the supplier relationship | No direct table grant | No direct access | Schema migration only |
| Commercial offer and price | No | Read only offers belonging to the scoped legal entity | No direct table grant; future API/RPC must enforce the same scope in the database | No direct access | Schema migration only |
| Create, edit, archive, restore, or delete supplier/identifier/offer data | Denied | Denied | Denied | Denied | Migration operations only, not application mutations |

Unauthenticated requests, missing/revoked membership, a foreign tenant, and a missing legal-entity scope are denied without revealing whether another tenant's row exists. Supplier-card reads are tenant-wide as approved; entity links and commercial terms remain scope-bound. If identifier ownership cannot be mapped unambiguously to the linked entity, access remains denied. Future quote changes must append a new immutable offer version; they must not overwrite history.

This approval does not create owner, buyer, finance, or other human roles and does not approve writes. sima_app currently has no supplier grants and there are no supplier routes/UI; sima_worker retains no direct table access. Any implementation must separately add server-side/RLS enforcement and cross-tenant/entity tests before runtime access is enabled. CP-002 and full G0 remain open; CP-012 policy and currency-source implementation are documented in `docs/compliance/CP-002-CP-012-CURRENCY-REVIEW-PACKET.md`. The SIX ISO 4217 source was selected, but no currency snapshot or runtime validation has been added.
