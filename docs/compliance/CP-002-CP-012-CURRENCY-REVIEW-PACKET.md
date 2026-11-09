# SIM — review-пакет CP-002, CP-012 и валютного справочника

> **Обновление бренда (2026-11-07):** актуальное имя продукта — SIM. Пакет подготовлен 2026-11-06 под прежним именем SIMA; источники и содержательные выводы не переписывались.

**Дата подготовки:** 2026-11-06.  
**Статус:** CP-002 не закрыт; владелец утвердил CP-012 technical baseline 2026-11-06, но числовые resource caps и постоянное хранение остаются gate conditions; источник кодов ISO 4217 от SIX выбран, snapshot/runtime validation не подключены. Только synthetic-only разработка. Это не юридическое, налоговое или аудиторское заключение.

## 1. CP-002: текущая доказательная база и блокеры

`docs/compliance/data-map.md` прямо указывает, что это начальная карта legacy CostPilot, а не инвентаризация фактического runtime SIM. Фактические провайдеры, договоры, регионы хранения, сроки retention и основания обработки не подтверждены. Владелец проекта отвечает за координацию; квалифицированные юрист РК и бухгалтер/налоговый специалист в записи G0 не назначены.

Проверены официальные источники, которые должен оценить профильный специалист:

- Закон РК №94-V «О персональных данных и их защите»: актуальная редакция в ИПС «Әділет» [текст закона](https://adilet.zan.kz/rus/docs/Z1300000094). В частности, действующий текст статьи 12 описывает накопление необходимых и достаточных данных, хранение персональных данных в базе/цифровом объекте на территории РК и срок хранения, связанный с достижением целей, если законом не предусмотрено иное. Объём применения к каждой категории SIM и все изменения/переходные положения должен подтвердить юрист; это не следует автоматически распространять на все коммерческие данные.
- Налоговый кодекс РК от 18.07.2025 №214-VIII: [официальная история редакций в «Әділет»](https://adilet.zan.kz/rus/docs/K2500000214/history). КГД указывает, что новый кодекс действует с 01.01.2026: [сообщение КГД](https://vko.kgd.gov.kz/ru/news/o-vybore-rezhima-nalogooblozheniya-8-161992). Бухгалтер/налоговый специалист должен проверить применимость действующей редакции и контрольные кейсы SIM по датам операций; здесь не утверждаются ставки, налоговые базы, право на зачёт или таможенная квалификация.

### Что нужно для закрытия CP-002

1. Назначить и записать ФИО/квалификацию правового проверяющего РК и бухгалтера/налогового специалиста; при необходимости — таможенного специалиста. Владелец может оставаться accountable за решение, но не заменять независимое заключение.
2. Сверить карту данных с фактическим runtime SIM: аккаунты и идентификаторы, поставщики/контакты, коммерческие условия, документы/строки, аудит и логи, резервные копии, support, optional AI (сейчас выключен). Для каждой категории указать цель, основание, субъект, поля, получателей и legal entity/tenant scope.
3. Зафиксировать фактических processors/subprocessors, договоры и регионы отдельно для веб-приложения, API, БД, Auth, object storage, backups, email, telemetry/logging и поддержки. Не выводить регион из бренда провайдера или региона CI.
4. Согласовать retention/deletion по каждой категории, включая версии и audit, экспорт/запрос субъекта, legal hold, резервные копии и сроки удаления после прекращения обслуживания.
5. Получить письменные выводы правового проверяющего по основаниям и ролям оператора/третьих лиц, локализации, трансграничным передачам, уведомлениям, договорным условиям и инцидентам.
6. Получить отдельную бухгалтерскую/налоговую проверку CP-001 control cases и описать допустимые профили расчёта. Версии тестов с арифметикой не равны заключению о применимости налогового правила.
7. Обновить карту и запись G0 только на основании фактических подтверждений. До этого реальные персональные/налоговые документы, hosted pilot и production остаются запрещены.

## 2. CP-012: предложенная безопасная политика файлов

Предлагаю утвердить только ограниченный первый контур загрузки структурированных таблиц:

- Разрешить CSV и обычный XLSX. CSV: UTF-8/UTF-8 BOM; Windows-1251 разрешать только при однозначном распознавании/явном выборе с preview. Не угадывать неоднозначную кодировку молча.
- Не принимать XLSM и макросы. В XLSX не исполнять формулы, внешние ссылки, embedded objects или активное содержимое; формульные/неподдерживаемые ячейки отмечать как ошибку/требующую ручной проверки.
- Отложить legacy XLS, PDF, DOC/DOCX и OCR в отдельные решения/парсеры после threat model и CP-002 review. Для PDF не включать AI/OCR в этот этап.
- Проверять расширение, MIME и сигнатуру файла; помещать загрузку в карантин; применять изолированный парсер без сети и исполнения кода. Для ZIP/XLSX ограничивать распакованный объём, число записей, глубину и коэффициент сжатия; повреждённые/подозрительные файлы отклонять.
- Оригиналы и результаты хранить только в закрытом tenant/legal-entity scope с opaque IDs и серверно проверяемым скачиванием. Контент файлов и реквизиты не писать в application logs, audit/outbox или ошибки.
- CP-013 задаёт проверку до 100 000 строк. Это целевое значение нагрузочной приёмки, не подтверждённый эксплуатационный лимит. Максимум байтов, распакованный размер, листы/колонки, CPU/RAM и wall-clock нужно установить по синтетическому стресс-тесту и держать конфигурируемыми.
- Не включать постоянное hosted-хранение и реальные файлы, пока CP-002/CP-003 не подтвердят регион, провайдера, договоры, retention, удаление и scanner. До этого разрешены только синтетические CI/локальные фикстуры в ephemeral storage с гарантированной очисткой. Если scanner недоступен — отклонять/удерживать файл, не пропускать его дальше.

Владелец подтвердил этот technical baseline 2026-11-06. Это не означает CP-012 runtime acceptance: парсер не реализован; resource caps должны быть измерены синтетическим стресс-тестом; provider/region, постоянное хранение и retention остаются закрыты до CP-002/CP-003. Реальные файлы и hosted upload не разрешены.

## 3. Авторитетный справочник валют

Выбран источник кодов — ISO 4217 от [SIX Financial Information](https://www.six-group.com/en/products-services/financial-information/market-reference-data/data-standards.html): SIX указывает, что является назначенным ISO Maintenance Agency и публикует текущий и исторический списки валютных кодов.

Реализационный контракт: фиксировать источник, дату получения, редакцию/дату вступления и SHA-256 использованного набора; обновления проводить по опубликованным amendments с code review; сохранять historical codes для уже сохранённых предложений и валидировать новые версии относительно их исходной даты. Справочник содержит коды/названия/minor-unit metadata; он не является источником обменных курсов и не включает FX-конвертацию. До включения набора проверить условия его использования и зафиксировать лицензионные сведения.

## 4. Следующий порядок

1. Владелец назначает профильных reviewers CP-002; CP-012 allowlist подтверждён 2026-11-06.
2. Reviewers выдают документированные заключения; фактические providers/regions и retention подтверждаются, карта данных и G0 обновляются.
3. Синтетический CP-012 parser/security suite устанавливает подтверждённые ресурсные caps; до этого ни один production upload path не включается.
4. После CP-002/CP-012 gates реализовать только read API по уже утверждённой матрице CP-011 и доказать tenant/legal-entity isolation synthetic SQL/API тестами. Grants не выдавать до готовой реализации и проверок.

**Не выполнено этим пакетом:** экспертная правовая/налоговая проверка, реальная инфраструктурная инвентаризация, CP-012 implementation/tests и измеренные caps, валютный snapshot/integration, закрытие G0, использование реальных данных или развёртывание.

## 5. Решение владельца по CP-012 — 2026-11-06

Владелец подтвердил proposed technical baseline: CSV и обычный XLSX; отложить XLS/XLSM/PDF/DOC/DOCX и OCR; кодировки CSV — UTF-8/BOM, Windows-1251 только при явном распознавании или выборе; не исполнять формулы/macros; изолированно проверять архивы; CP-013 target — 100 000 строк, остальные лимиты определить стресс-тестом; не разрешать постоянное hosted-хранение и реальные файлы до CP-002/CP-003; не придумывать retention. Это одобрение политики, а не экспертное правовое заключение и не включение функции загрузки.
## 6. Reviewer assignment status — owner response 2026-11-06

The owner confirmed: a Kazakhstan legal reviewer is not yet appointed; an accounting/tax reviewer is not yet appointed; whether a customs specialist is needed is not yet known. The owner remains accountable for coordinating the review. This status does not constitute legal/tax approval; CP-002 and full G0 remain open.

Next owner action: identify and appoint the legal and accounting/tax reviewers, and ask the legal reviewer whether the R1 import scope requires a customs specialist. Until their written review is recorded, only synthetic data may be used.

## 7. CP-001 outcome metrics confirmed by owner — 2026-11-06

The owner confirmed three usefulness metrics for the initial pilot:

1. Time from starting shipment preparation to a human-approved cost calculation.
2. Share of shipment lines accepted without manual correction after import/reconciliation.
3. Difference between planned and actual landed cost after actual expenses are confirmed.

These are outcome measures, not calculation rules. Numeric targets are not set. Before measuring, define start/stop events, numerator/denominator, cohort, observation period, baseline and accountable person. The second metric depends on CP-012/013 import implementation; the third depends on confirmed actual expense capture and accountant/tax validation. The owner-confirmed metrics replace the earlier draft set in the 2026-11-05 G0 record; they do not change any financial formula or close CP-001. The source-of-truth mapping is now confirmed in §8; metric definitions/baselines, field-level version and override details, FX source/date selection, and professional validation of KZ-01/EA-01/IM-01 remain open.

## 8. CP-001 source-of-truth mapping confirmed by owner — 2026-11-06

The owner confirmed this initial source hierarchy:

| Value | Primary source | Correction/history rule |
| --- | --- | --- |
| Invoice quantity, amount, and currency | Source invoice | Parsed values are not authoritative until a person confirms them; corrections are explicit and auditable |
| SIM product identity | Confirmed catalog mapping | Supplier SKU is a source identifier, not a product ID; ambiguous matches require manual resolution |
| Supplier commercial price and terms | Immutable supplier-offer version for the applicable legal entity | A newer offer does not overwrite the selected historical version |
| Planned FX rate | Separately approved exchange-rate source and effective date | Source and date are still undecided; the SIX/ISO 4217 code list is not an FX-rate source |
| Planned and actual expenses | Supporting document or explicitly confirmed user entry | Plan and actual are stored separately; corrections remain attributable/versioned |
| Tax assessment | Specialist-reviewed rules for the operation date | Not accepted as validated until accountant/tax sign-off; no tax formula is established by this mapping |

This mapping does not select a currency-rate source, define exchange-date rules, validate tax treatment, or change calculation formulas. Field-level source/version/override contracts and the KZ-01, EA-01 and IM-01 expected results still require expert review.
