Warning: truncated output (original token count: 23711)
Total output lines: 581

# SIM — статус реализации
## CP-009 — синхронизация языка между вкладками (локальная разработка, 2026-12-06)

Переключение RU/KK теперь сохраняется в `localStorage` и синхронизирует открытую страницу в другой вкладке того же origin через событие `storage`. Сброс/удаление предпочтения возвращает русский язык; изменения объявляются на текущем языке через live status. Это только интерфейсное поведение: серверная сессия, OIDC, API, tenant checks и права не менялись.

Изменены `apps/web/app/locale-preference.ts`, `apps/web/app/entry-screen.tsx` и `apps/web/app/workspace/workspace-shell.tsx`. Пользовательский diff `apps/web/tests/cp009-web.spec.ts` сохранён без изменений. Для этой небольшой доработки TypeScript, Playwright и production build не запускались; предыдущие результаты не подтверждают межвкладочную синхронизацию. Работа остаётся локальной и незакоммиченной.

## CP-002/CP-003 — предварительный KZ-only baseline (2026-12-04)

Владелец подтвердил KZ-only как предварительное инженерное ограничение. Подготовлено сравнение собственного серверного помещения в РК и KZ-дата-центра/облака, включая БД, резервные копии, файлы, журналы, мониторинг и Auth, и перечень подтверждений от поставщиков: [CP-003 hosting comparison](compliance/CP-003-HOSTING-OPTIONS-KZ-2026-12-04.md). Для сбора конкретных предложений добавлена [форма сравнения](compliance/CP-003-PROVIDER-OFFER-WORKSHEET-2026-12-04.md). Это не юридическое заключение и не решение о провайдере.

Юрист РК не назначен; площадка и регионы сервисов, предложения, договоры/DPA, субобработчики, SLA, стоимость, цели/измерения RPO/RTO и протокол восстановления отсутствуют. Hosted ZITADEL (ЕС) остаётся неподключённым до CP-002/CP-003 review. CP-002 и CP-003 открыты; развёртывания не было. **Full G0 — NOT PASSED; M2 Runtime — BLOCKED.**

## CP-009 — RU/KK локализация публичного экрана (локальная синтетическая проверка, 2026-11-10)

Локальная feature-ветка `codex/sim-cp009-entry-bilingual-20261110` создана от проверенной копии на HEAD `fcb58d57b96903697886d05e68415e29f499559d`. На момент проверки исходная локальная ветка `codex/sim-zitadel-oidc-20261109` расходилась с имеющимся `origin` (ahead 1 / behind 3); удалённые refs не обновлялись. Работа не коммитилась и не отправлялась.

Публичный экран входа теперь имеет русский и казахский тексты с клавиатурно доступным переключателем. Выбор хранится под ключом `sim.locale` и применяется также в рабочем пространстве; неизвестное значение или недоступность localStorage безопасно возвращает русский язык. Обновление касается только представления: OIDC, API, session/membership checks и права не менялись.

Локальные проверки текущего working tree:

- `npm run typecheck` — **PASS**.
- Focused Playwright `tests/cp009-entry-locale.spec.ts` — **3/3 PASS**.
- Полный Playwright подтверждён пользователем из обычного PowerShell через `npm.cmd` и `PLAYWRIGHT_BROWSERS_PATH=0`: **33 passed, 3 skipped (36 всего), 59.4 s**, штатное завершение. Три пропуска — FastAPI loopback-сценарии, отключённые без `SIMA_LOOPBACK_API_E2E`; сообщение Next Fast Refresh о full reload было предупреждением. Предыдущие прогоны из sandbox не завершались на teardown; результат обычного Windows-запуска supersedes их.
- `npm run build` — **PASS**, Next.js 15.5.28; стандартная сборка прошла после повторного запуска без изменений конфигурации. Предшествующий `EPERM` не воспроизвёлся: ACL не показывал постоянного запрета записи, а создание целевого каталога вручную прошло. Точный триггер остаётся неустановленным; минимальное действие — повторить стандартную сборку без параллельной записи в `.next`, не добавляя постоянный `distDir` workaround.

### Повторная диагностика EPERM (2026-12-04)

До стандартного production build Next.js был остановлен: `Get-Process -Name node` не вернул процессов, слушателей на `4173` и `4174` не было. Папки `.next/server/app` и `.next/server/app/workspace` имеют обычные атрибуты Directory; ACL даёт текущему пользователю Full Control. Пробное создание и удаление отдельной папки в `.next/server/app` прошло. Defender Operational log прочитать не удалось (`UnauthorizedAccessException`), поэтому возможную внешнюю блокировку этим журналом проверить нельзя.

Стандартный `npm.cmd run build` повторён без флагов и изменений конфигурации: **PASS**, exit code 0, Next.js 15.5.28; компиляция прошла, валидация типов прошла, статические страницы сгенерированы **5/5**, сбор трасс завершена. После сборки Node-процессов и слушателей `4173`/`4174` также нет. Предыдущий `EPERM` в этом запуске не воспроизвёлся. Его точный триггер остаётся неизвестным; причина не приписывается ACL, Defender или параллельному процессу без доказательств. `next.config.ts` не менялся, постоянный `distDir` workaround не вводился.

### Повторная приёмка CP-009 и EPERM (2026-12-04)

`npm.cmd run typecheck` прошёл, exit code 0. Полный Playwright с одним worker, `PLAYWRIGHT_BROWSERS_PATH=0`, `SIMA_LOOPBACK_API_E2E=true`, `SIMA_API_ORIGIN=http://127.0.0.1:4174` и локальным `UV_CACHE_DIR` напечатал `ok` для всех **39/39 сценариев**, включая 3 FastAPI loopback-сценария. И запуск через `npm.cmd`, и прямой вызов Playwright CLI дошли до последнего теста, но после него не вернули агрегированный итог или код завершения; оба runner были остановлены после зависания teardown. Поэтому для этой сессии фиксируются 39 индивидуальных `ok`, но не clean exit/PASS runner. Предварительная ошибка первой попытки была только неверным PATH до `uv`; после исправления `uv run` подтвердил Python 3.14.10.

Перед стандартной сборкой Node-процессов и слушателей на `4173/4174` не было. `npm.cmd run build` на Next.js 15.5.28 завершился **FAIL**, exit code 1, с полным существенным выводом:

```text
> sima-web@0.1.0 build
> next build
▲ Next.js 15.5.28
Creating an optimized production build ...
Failed to compile.
Error: EPERM: operation not permitted, mkdir 'C:\Users\ecogr\Documents\Codex\2026-11-09\SIM\apps\web\.next\server\app\workspace'
Build failed because of webpack errors
```

После отказа target и родители существуют как обычные Directory; ACL предоставляет текущему пользователю Full Control, а отдельный пробный каталог в `.next/server/app` создался и удалился. Node/listener после сборки отсутствуют. Defender Operational log недоступен (`UnauthorizedAccessException`), handle/Procmon утилиты отсутствуют. Ошибка воспроизводится непостоянно: предыдущая стандартная сборка прошла, эта повторная — нет. Точный триггер не установлен; не обвиняются ACL, Defender или процесс без доказательств. `next.config.ts` не менялся, `distDir` workaround не использовался; auth/API-код и пользовательский diff `apps/web/tests/cp009-web.spec.ts` не редактировались. `.env` нет; коммита, push, OIDC, 1С и deploy не было.

### Локальная проверка сервисов и same-origin rewrite (2026-12-03; UI checks 2026-12-04)

В текущей локальной копии `codex/sim-cp009-entry-bilingual-20261110` на HEAD `fcb58d57b96903697886d05e68415e29f499559d` проверены HTTP-маршруты: FastAPI `GET http://127.0.0.1:8000/health/live` — **200**, `{"status":"ok"}`; Next.js `GET http://127.0.0.1:4173/` — **200**; same-origin `GET http://127.0.0.1:4173/v1/auth/session` — **503**, `{"detail":"authentication_not_configured"}`, с заголовками ответа Uvicorn. Это подтверждает доступность локальных процессов, проксирование запроса сессии к FastAPI и fail-closed ответ при не настроенной аутентификации. Маршрут входа не вызывался; hosted OIDC, callback, создание сессии, membership и logout не проверялись.

Полный Playwright повторён 2026-12-04 с `PLAYWRIGHT_BROWSERS_PATH=0`: **36 passed, 3 skipped из 39**, exit code 0, 2.0 min. Первый запуск без этой переменной завершился ошибками старта Chromium до выполнения сценариев; он superseded успешным повтором. Три пропуска — только `synthetic-api-loopback.spec.ts`, требующий `SIMA_LOOPBACK_API_E2E=true` и отдельный тестовый FastAPI на `127.0.0.1:4174`; текущий Next.js уже работает на `4173`, отдельный harness не запускался. `npm.cmd run typecheck` повторён — **PASS**, exit code 0. Production build в этой проверке не запускался, поскольку активный dev-сервер использует `.next`; последняя ранее зафиксированная стандартная сборка — PASS, переменный `EPERM` остаётся без установленной причины. Нет `.env`, секретов, hosted-входа, подключения 1С, коммита, push или deploy. Full G0 **NOT PASSED**; M2 Runtime **BLOCKED**.

**Дополнительная попытка выполнить loopback cases (2026-12-04):** `uv` отсутствовал в PATH; CLI `uv 0.13.7` установлен только в существующий игнорируемый `apps/api/.venv` (системные зависимости проекта и lock-файл не менялись). `uv run --project . --locked --no-sync` подтвердил Python 3.14.10 и Uvicorn 0.54.0. Запуск с `SIMA_LOOPBACK_API_E2E=true`, `SIMA_API_ORIGIN=http://127.0.0.1:4174` и `PLAYWRIGHT_BROWSERS_PATH=0` поднял тестовый FastAPI на `:4174`, но переиспользовал Next.js на `:4173`. Два точных несоответствия: dashboard ожидал 200, получил 404; anonymous session ожидал 401, получил 503. До итоговой сводки runner завис на teardown и был прерван, поэтому успешный exit code отсутствует и этот запуск не считается PASS. Повтор с `CI=true` принудительно запретил reuse, но остановился до начала тестов: Playwright сообщил, что `:4173` уже используется. `Get-NetTCPConnection`, `netstat` и `Get-Process node` не раскрыли владельца порта; неизвестный процесс не завершался. Для корректного повтора владелец должен остановить свой Next.js через `Ctrl+C`; после освобождения порта полный тестовый harness сможет поднять свой Next с origin `:4174`. Изменений runtime/API не внесено.

После подтверждения владельца, что Next.js остановлен, проверки не нашли видимый Node/listener на `4173`/`4174`. Тем не менее Playwright-запуск с `CI=true`, а затем локальный запуск после запуска отдельного Next.js, более 120 секунд не вывели старта обоих webServer или тестов; оба принадлежащих нам runner-процесса были прерваны, результатов тестов нет. Отдельно запущенный Next.js сообщил `Ready`, но не отвечал из других exec-сессий. Подтверждённый дефект конфигурации harness исправлен: при `SIMA_LOOPBACK_API_E2E=true` `reuseExistingServer` теперь выключен для Next.js, чтобы не использовать сервер с чужим API origin; стандартный UI-прогон сохраняет прежний reuse. `npm.cmd run typecheck` после изменения — **PASS**, exit code 0. В рамках этих попыток три loopback-сценария ещё не были подтверждены; runtime/API не менялись.

**Успешный запуск владельцем в обычном PowerShell (2026-12-04):** полный Playwright выполнен с `PLAYWRIGHT_BROWSERS_PATH=0`, `SIMA_LOOPBACK_API_E2E=true`, `SIMA_API_ORIGIN=http://127.0.0.1:4174` и `uv` из `apps/api/.venv`. В предоставленном выводе итог **39 passed (1.1 min)**; все три loopback-сценария вошли в полный набор. Exit code в присланном фрагменте не отображён, поэтому фиксируется только сводка runner. Это supersedes предыдущие локальные попытки со skip/неуспешным teardown. Реальная аутентификация, hosted ZITADEL, 1С и данные не использовались.

### Финальный review локального diff (2026-12-04)

Проверена текущая ветка `codex/sim-cp009-entry-bilingual-20261110`, HEAD `fcb58d57b96903697886d05e68415e29f499559d`; пользовательский diff в `apps/web/tests/cp009-web.spec.ts` сохранён. По ручному просмотру изменений подтверждённого дефекта auth/API/business behavior не выявлено; Playwright config меняет только запуск harness: при `SIMA_LOOPBACK_API_E2E=true` Next.js не переиспользует существующий сервер. `git diff --check` — **PASS**; `npm.cmd run typecheck` — **PASS**, exit code 0.

Production build разрешённой проверкой выполнен дважды при остановленном Next.js. Оба раза стандартный `npm.cmd run build` на Next.js 15.5.28 завершился одинаково: `EPERM: operation not permitted, mkdir 'C:\\Users\\ecogr\\Documents\\Codex\\2026-11-09\\SIM\\apps\\web\\.next\\server\\app\\workspace'`. Node-процессы/слушатель `:4173` отсутствовали; ACL каталога `apps/web/.next/server/app` предоставляет текущему пользователю Full Control, целевой каталог существует после ошибки. Причина остаётся неустановленной; `next.config.ts` и бизнес/auth поведение для обхода не менялись. `.env` отсутствует, коммита/push/deploy нет. Full G0 **NOT PASSED**; M2 Runtime **BLOCKED**.

В `apps/web/tests/cp009-web.spec.ts` до начала этой работы уже было пользовательское незакоммиченное изменение; файл не редактировался в рамках этого шага, но его содержимое участвовало в полном Playwright-прогоне. Chromium установлен только в игнорируемый локальный `node_modules`; зависимости и lockfile не менялись. `.env` не создавался. GitHub Actions, OIDC-вход, 1С и деплой не запускались. Full G0 **NOT PASSED**; M2 Runtime **BLOCKED**.

### Дополнительная проверка RU/KK экрана входа (2026-11-10)

На 320 px синтетический тест выявил горизонтальное переполнение из-за казахского заголовка: его scroll width составляла 317 px при доступной ширине 282 px. Исправление ограничено размером заголовка до 34 px для viewport до 360 px. Также повышен контраст сноски до цвета `--muted`; тест проверяет WCAG AA порог 4.5:1. Поддержка reduced motion уже существовала в общей media rule; новый тест проверяет сокращение длительности анимации до 0.01 ms и отсутствие повторов, runtime-правило не дублировалось.

Последняя локальная проверка: полный Playwright — **36 passed, 3 skipped из 39**, exit code 0, 1.4 min; пропущены три FastAPI loopback-теста, для которых не включён `SIMA_LOOPBACK_API_E2E`. TypeScript — **PASS**. Стандартный `npm run build` — **FAIL** с Windows `EPERM` при создании `.next/server/app/workspace`; повторный production build с временным локальным `distDir` прошёл, включая compile, lint/type validation, генерацию статических страниц и сбор трасс. Временная настройка `next.config.ts` удалена; игнорируемый каталог `.next-local-check-entry-20261110` остался локально, так как очистку заблокировала sandbox permission policy. `next-env.d.ts` получил стандартную сгенерированную ссылку Next.js на route types. Пользовательский diff в `apps/web/tests/cp009-web.spec.ts` сохранён и вошёл в полный прогон. `.env`, секреты, OIDC/1С-соединение, коммиты, push и деплой не выполнялись. Full G0 **NOT PASSED**; M2 Runtime **BLOCKED**.

### Диагностика стандартной Windows-сборки (2026-11-10)

После локальной приёмки стандартный `npm run build` повторно падал с `EPERM: mkdir` внутри `.next`: ошибка перемещалась между `server/app/workspace` и `static/chunks/app/workspace`. Перед повторами не было процессов Node и слушателей 4173/4174; целевые каталоги отсутствовали, файлового конфликта не найдено, ACL текущего пользователя показывает Full Control. Прямая проверка `node fs.mkdir` для того же отсутствовавшего пути прошла и пробный пустой каталог был удалён. Defender event log недоступен этому процессу (`UnauthorizedAccessException`), поэтому внешнюю блокировку проверить не удалось.

Эксперимент с `experimental.webpackBuildWorker: false` дал один успешный production build, но повтор с той же настройкой снова завершился `EPERM`; временное изменение удалено и не считается исправлением. После возврата исходного `next.config.ts` ещё один стандартный `npm run build` в обычном `.next` завершился **PASS** (Next.js 15.5.28, compile, type validation, static pages 5/5, build traces, exit code 0). Исходники и конфигурация не менялись для достижения этого результата. Таким образом, `EPERM` был непостоянным, но его точный триггер не установлен; подтверждённой постоянной блокировки ACL, процесса или конфликта файла не найдено. Постоянный `distDir` workaround и настройки worker не оставлены.


> **Текущая марка (решение владельца, 2026-11-07): SIM — Smart Integrated Management.** `SIMA` сохранено только в исторических baseline/этапах, именах веток и совместимом API-заголовке. M0 не выявил подтверждённых кандидатов на удаление legacy-файлов; CostPilot материалы оставлены как источник для проверки переноса и формул. Full G0: **NOT PASSED**.

## CP-009 — ZITADEL browser OIDC (draft PR; client secret and hosted login unverified)

Branch `codex/sim-zitadel-oidc-20261109`; PR #59 remains open/draft on base `codex/sim-cp009-nav-all-sections-20261108`. Original implementation SHA `83f3f5f978971dc2f6fbae1c829f43fbb41e8368`; callback integration fix SHA `a2f1770a321ab20ceb069877850f3c3e60e13da5`.

The owner corrected the issuer to `https://sim-dev-ukf4rh.eu1.zitadel.cloud` on 2026-11-10. Read-only Discovery returned HTTP 200 with an exact issuer match. The console confirms the `SIM Web` app type `Web`, response `Code`, authentication `Basic`, grant `Authorization Code`, exact Redirect URI `http://127.0.0.1:4173/api/auth/callback/zitadel`, and exact Post Logout URI `http://127.0.0.1:4173/`. After owner approval, Development Mode is enabled and both loopback HTTP entries display valid. Basic requires a Client Secret at token exchange; no secret was stored or sent. The owner selected EU, but CP-002/CP-003 remain open. Local worktree `fcb58d5` (not exact PR head) passed 14/14 OIDC API unit tests, 3/3 synthetic loopback Playwright tests, and TypeScript; production build passed using temporary output directory `build` after default `.next` returned EPERM, and temporary config changes were reverted. GitHub Actions on PR head `44df36a44b4c00d5c409654c569a37585dd83097` failed before steps (API 42688391630, Web 42688391724); no tests/build ran on that SHA. The actual API origin `http://127.0.0.1:8000`, hosted login, token exchange, and authenticated session remain unverified. No `.env`, secret, or token was created or committed.

**Observed:** the prior issuer `https://simplkz.eu1.zitadel.cloud` returned HTTP 404 on 2026-11-09. The corrected issuer and synthetic flow-initiation parameters passed read-only checks on 2026-11-10. No account login, token exchange, callback, or session has been completed.

On implementation SHA `a2f1770a321ab20ceb069877850f3c3e60e13da5`, API run [42615238662](https://github.com/Simplkz/SIM/actions/runs/42615238662) and Web run [42615238360](https://github.com/Simplkz/SIM/actions/runs/42615238360) failed before workflow steps. One retry per workflow produced the same result; job steps were empty and log retrieval returned `404 BlobNotFound`. Therefore the tests, TypeScript, Playwright and production build did not execute.

No schema, roles, permissions, CP-007 policy, tenant policy, or 1C integration changed. Vercel branch exclusion remains set and no deploy ran. Full G0 **NOT PASSED**; M2 Runtime **BLOCKED**.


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
- Historical CP-009 snapshot before the ZITADEL follow-up: browser OIDC and provider setup were not implemented. Current branch adds a ZITADEL-configurable browser flow; actual issuer setup remains unverified. API/domain data loading, server-rendered tenant selection, catalog CRUD, roles/permissions UI, notification service, domain operations, and public Preview remain outside this shell. Local machine/browser checks were not run; browser tests ran inside GitHub Actions only.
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

On code head `b525da5b172cec71a9f5af6124cfef077c41bc8d`, API [GitHub Actions run 42249905214: PASS](https://github.com/Simplkz/SIM/actions/runs/42249905214)…3711 tokens truncated…is implemented. The owner directed audit retention to wait for counsel; no period is set. The RK lawyer and finance/tax specialist remain unassigned, customs-specialist need is unknown, and “owner/administrator” is recorded as the 1C environment responsibility label without evidence of a named 1C administrator or an actual isolated test environment. Required legal/finance opinions, service/region map, provider offers, measured DR rehearsal, and 1C version/isolation/access evidence remain open. Full G0 remains **NOT PASSED**.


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

## ZITADEL browser logout CSRF hardening

A focused review found that the browser OIDC logout route revoked the SIM session without checking request origin. The route now rejects missing or foreign origins before touching the session store; it compares the request origin with the configured callback URI origin and permits a same-origin Referer fallback only when Origin is absent. Synthetic ASGI regression tests cover same-origin success, foreign/missing-origin refusal without revocation, and the Referer fallback. GitHub Actions must still execute these checks; no hosted ZITADEL flow has run.

## CP-009 — RU/KK screen-reader announcement and local acceptance (2026-12-04)

The entry-screen language toggle now emits a localized polite status announcement after switching RU/KK. This is a presentation/accessibility improvement only; authentication and server behavior are unchanged. Focused `npm.cmd run typecheck` passed, exit code 0. Full synthetic Playwright with `SIMA_LOOPBACK_API_E2E=true`, `SIMA_API_ORIGIN=http://127.0.0.1:4174`, one worker and a temporary config using already-started local servers completed **39/39 passed**, **1.2 min**, Playwright exit code 0. All three loopback API scenarios were included. The standard project config was not changed for this workaround; its temporary copy was removed and the ports were later confirmed free.

Standard `npm.cmd run build` on Next.js 15.5.28 failed, exit code 1: `EPERM: operation not permitted, mkdir 'C:\Users\ecogr\Documents\Codex\2026-11-09\SIM\apps\web\.next\types\app\workspace'`. The parent `.next/types/app` is an ordinary directory and its ACL grants the current user Full Control; the target directory was absent after the failure. The exact trigger remains unconfirmed. No `next.config.ts` change or `distDir` workaround was made. The user's pre-existing change in `apps/web/tests/cp009-web.spec.ts` remains untouched. No `.env`, hosted OIDC, 1C, commit, push or deployment. **Full G0 remains NOT PASSED; M2 Runtime remains BLOCKED.**

### Дополнительная диагностика EPERM (2026-12-04)

После сбоя проверено: `.next/types/app` — обычный каталог, ACL предоставляет `LENOVO\ecogr` Full Control, target `workspace` отсутствовал. До проверки не было listener на `4173/4174` или Node/Python/uv процессов. Прямой Node probe выполнил `mkdirSync` и `rmdirSync` на том же target успешно, поэтому статический отказ обычных ACL не подтверждён. Токен текущего процесса имеет Low integrity; прочитать SACL/mandatory label нельзя без `SeSecurityPrivilege`. `Get-MpPreference` недоступен из-за ошибки загрузки Windows PowerShell remoting module, Defender Operational log возвращает `UnauthorizedAccessException`; `handle.exe`/Process Monitor отсутствуют. Причина непостоянного EPERM остаётся неизвестной. Runtime/config не менялись и обход не применялся. После этой диагностики проверки не повторялись: подтверждённого исправления нет. Пользовательский diff `apps/web/tests/cp009-web.spec.ts` сохранён. Full G0 **NOT PASSED**, M2 Runtime **BLOCKED**.

## CP-009 — успешный полный локальный прогон (2026-12-04)

Стандартный Playwright `webServer` teardown зависал после `Terminating the WebServer`, несмотря на `ok` для тестов. Для получения завершённого результата tracked config и приложение не менялись: synthetic FastAPI и Next.js запущены отдельно, временная копия Playwright config импортировала исходный `playwright.config.ts` и меняла только `reuseExistingServer=true`. Полный набор завершился: **39 passed (1.0 min), exit code 0**, включая 3 loopback сценария. Временный конфиг/логи удалены; созданные этой командой процессы остановлены, порты `4173/4174` свободны.

`npm.cmd run typecheck` — **PASS**, exit code 0. При остановленном Next.js стандартный `npm.cmd run build` — **PASS**, Next.js 15.5.28, exit code 0; type validation, static pages **5/5** и build traces завершены. `EPERM` на `.next/server/app/workspace` в этой повторной сборке не проявился. ACL и create/remove probe были успешны и в момент прежнего отказа, поэтому точный источник прежней ошибки не установлен и исправленным не считается. `next.config.ts` не менялся, `distDir` workaround не применялся. Все исходные diff, включая пользовательский `apps/web/tests/cp009-web.spec.ts`, сохранены. `.env`, OIDC/1С, commits, push и deploy не использовались.

### CP-009 — повторная проверка build/loopback (2026-12-04)

- Full Playwright: **39/39, 59.2 s, exit 0**, включая все три loopback-сценария. Для штатного завершения runner тест использовал временный config без Playwright-managed servers; FastAPI и Next.js были запущены отдельно на 127.0.0.1:4174 и :4173. Временный config удалён, оба сервера остановлены, порты освобождены.
- npm.cmd run typecheck: **PASS, exit 0**.
- Обычный production build на Next.js 15.5.28: **EPERM, exit 1** на .next/server/app/workspace; диагностический повтор с временным Node hook и следующий обычный повтор оба **PASS, exit 0**.
- Hook показал два EEXIST из Next/Webpack mkdirp (emitFiles) на том же каталоге в успешной трассированной сборке. Прямые проверки доступа и ACL успешны. Совпадение по пути указывает на повторную/параллельную попытку создать каталог, но не доказывает источник EPERM; причина остаётся **неизвестной**.
- next.config.ts и build settings не менялись, distDir workaround не добавлялся, кодовый дефект не подтверждён. Сохранены пользовательские diff, включая apps/web/tests/cp009-web.spec.ts. Full G0 **NOT PASSED**, M2 Runtime **BLOCKED**.

### CP-009 — callsite диагностика EPERM (2026-12-04)

Стандартный build повторно завершился EPERM на .next/types/app/workspace. Временный Node fs hook непосредственно зафиксировал fs.mkdir(callback), errno -4048, syscall mkdir; перед вызовом target отсутствовал. Stack: Next bundled Webpack mkdirp → emitFiles → WriteFileJob.ondone. Тот же проход создал .next/server/app/workspace первым mkdir, повторный mkdir получил EEXIST.

После отказа синхронные, callback- и promises-based Node mkdir/rmdir probes на точном types target прошли 15/15 раз. ACL текущего пользователя — Full Control; каталог не является reparse point. WPR FileIO start запрещён текущему токену: 0x80070005 Access is denied, ETL не создан, WPR не оставлен активным. Это локализует вызывающий код, но не первопричину Win32 отказа. Исходники и next.config.ts не менялись; workaround не добавлен; повторные TypeScript/Playwright/build отложены до подтверждённой причины и безопасного исправления. Все текущие diff, включая пользовательский cp009-web.spec.ts, сохранены.

## CP-009 — RU/KK cross-tab preference check (2026-12-06)

Added a synthetic browser case for the entry screen and workspace in two same-origin tabs. It checks RU→KK and KK→RU propagation, resetting to RU when `sim.locale` is removed in the other tab, and continued keyboard use after that tab closes. The focused case passed **1/1 (11.7 s, exit 0)**; the complete `cp009-entry-locale.spec.ts` file passed **9/9 (16.2 s, exit 0)** on Chromium. The tests used synthetic responses only.

`git diff --check` and `npm.cmd run typecheck` passed (exit 0). Standard production build on Next.js 15.5.28 failed (exit 1): `EPERM: operation not permitted, mkdir 'C:\Users\ecogr\Documents\Codex\2026-11-09\SIM\apps\web\.next\server\app\workspace'`. The exact system cause remains unknown; no source/build configuration workaround was applied. The managed Playwright `webServer` attempt did not return a final summary and was interrupted; successful results above came from an externally started local Next.js server and a temporary Playwright config without `webServer`, which was removed afterward. The server was stopped and checked ports were free before build.

The pre-existing user diff in `apps/web/tests/cp009-web.spec.ts` remains untouched (`12` insertions, `2` deletions). No `.env`, secret, hosted ZITADEL, 1C, commit, push, or deployment was used. Full G0 remains **NOT PASSED**; M2 Runtime remains **BLOCKED**.

## CP-009 — полный локальный повтор (2026-12-06)

После разрешения локального loopback для этой тестовой сессии синтетические FastAPI и Next.js отвечали на `127.0.0.1:4174` и `:4173`. Полный Playwright завершился штатно: **40/40 passed (1.0 min), exit 0**, включая три синтетических loopback сценария и тест межвкладочной синхронизации RU/KK. Для устранения зависания teardown Playwright использовал временную копию конфигурации с `reuseExistingServer: true` и заранее поднятые серверы. Временная конфигурация удалена; оба принадлежащих тесту сервера остановлены. Наблюдаемая проблема штатного harness — отсутствие итоговой сводки при управляемом им lifecycle `webServer`; точный источник ожидания/зависания внутри Windows process tree не установлен.

`git diff --check` — **PASS, exit 0**; `npm.cmd run typecheck` — **PASS, exit 0**. Обычный `npm.cmd run build`, запущенный после остановки Next.js и проверки свободных портов, завершился **PASS, exit 0** на Next.js 15.5.28; static pages **5/5**. На этот раз `EPERM` не воспроизвёлся. Перед сборкой `.next/server/app/workspace` был обычным каталогом с ACL Full Control для текущего пользователя; Node и listeners отсутствовали. Точный системный источник прежнего intermittent `EPERM` остаётся **неизвестным**: текущий процесс не администратор, WPR не записывал трассу; код и `next.config.ts` не изменялись, workaround для `distDir` не применялся.

Пользовательский diff `apps/web/tests/cp009-web.spec.ts` сохранён (12 добавлений, 2 удаления). Никаких `.env`, секретов, OIDC, 1С, commit, push или deployment не было. Full G0 остаётся **NOT PASSED**, M2 Runtime — **BLOCKED**.

## CP-009 — повтор TypeScript, Playwright и build (2026-12-06)

Ветка `codex/sim-cp009-entry-bilingual-20261110`, HEAD `fcb58d57b96903697886d05e68415e29f499559d`: `git diff --check` — **PASS (exit 0)**; `npm.cmd run typecheck` — **PASS (exit 0)**; полный синтетический Playwright — **40/40 passed (1.1 min, exit 0)**, включая три loopback-сценария. Временная конфигурация тестового запуска удалена, принадлежащие прогону серверы остановлены.

При остановленном Next.js стандартный `npm.cmd run build` на Next.js 15.5.28 завершился **FAIL (exit 1)** с точным сообщением `EPERM: operation not permitted, mkdir 'C:\Users\ecogr\Documents\Codex\2026-11-09\SIM\apps\web\.next\types\app\workspace'`. После сбоя target отсутствует; parent — обычный каталог, ACL для `LENOVO\ecogr` содержит Full Control. До и после проверки не было Node/Python процессов или слушателей на 4173/4174.

Сохранённая привилегированная FileIO ETL относится к 2026-12-04, не к этому build; потерянных событий нет. На `.next\server\app\workspace` она показывает успешное создание (`STATUS_SUCCESS`); найденные в том процессе `STATUS_ACCESS_DENIED` относятся к `C:\Program Files\nodejs\node.exe`. Это не устанавливает причину отказа сегодняшнего `mkdir` в `.next\types\app\workspace`. WPR сейчас не записывает; первопричина остаётся **UNKNOWN**. Исходники и `next.config.ts` не изменялись, `distDir` workaround не добавлен. Пользовательский `apps/web/tests/cp009-web.spec.ts` diff сохранён (12+/2−). `.env`, OIDC/ZITADEL, 1С, commit, push и deployment не использовались.

### WPR privilege check (2026-12-07)

Текущий процесс не elevated (`IsAdministrator=False`). Повторный `wpr -start FileIO -filemode` вернул `0x80070005 Access is denied`; `wpr -status` подтвердил, что запись не началась, новый ETL не создан. Значит трасса самого EPERM-сбоя недоступна из текущей сессии. Причина не подтверждена, поэтому код и конфигурация не менялись и следующий цикл TypeScript/Playwright/build после исправления не запускался.


## CP-009 — мобильные карточки предложений поставщиков (2026-12-07)

В draft PR [#65](https://github.com/Simplkz/SIM/pull/65), поверх draft PR #64, мобильные read-only карточки предложений показывают условия количества на русском и казахском. Для известных кодов используются уже утверждённые UI-подписи; неизвестные коды остаются исходными. Данные/суммы не пересчитываются, API и авторизация не менялись.

Проверка кода на SHA `6467843501799ba0688bc3b2232f15256941dd45`: Web push run [47838680872](https://github.com/Simplkz/SIM/actions/runs/47838680872) и PR run [47838701996](https://github.com/Simplkz/SIM/actions/runs/47838701996) завершились успешно. TypeScript — PASS; полный Playwright — **43/43 PASS** (push log: 52.2 s); production build — PASS на Next.js 15.5.28. Предыдущие итерации выявили ошибки только в новом тесте (мобильная навигация и сравнение локализованной подписи); они исправлены и повторно проверены на указанном SHA.

Ветка `codex/sim-cp009-mobile-offer-cards-20261207` исключена из Vercel Preview; деплой этой ветки не запускался. PR #65 открыт в draft, не слит; main, staging и production не менялись. Synthetic fixtures only. Full G0 остаётся **NOT PASSED**, M2 Runtime — **BLOCKED**.

## CP-009 — мобильная читаемость карточек предложений (2026-12-08)

В draft PR [#66](https://github.com/Simplkz/SIM/pull/66) зафиксирован synthetic acceptance baseline для 320 CSS px: семантические `ul/li`, без искусственных tab stops, текст условий не меньше 12 px, заголовок товара не меньше 14 px, контраст текста не ниже 4.5:1, карточка без обрезания и горизонтальной прокрутки; это проектные критерии читаемости, не заявление о сертификации WCAG. Playwright подтвердил дефект исходных стилей (метаданные 11 px); CSS карточек изменён только до 12/14 px.

На code SHA `989ece8cf22b199e5e0f9931be08521366c3d672` Web push run [47899653308](https://github.com/Simplkz/SIM/actions/runs/47899653308) завершился успешно: TypeScript PASS, Playwright **44/44 PASS**, production build PASS (Next.js 15.5.28). PR run [47899658102](https://github.com/Simplkz/SIM/actions/runs/47899658102) на момент этой записи оставался в очереди; он не считается успешным.

Ветка `codex/sim-cp009-mobile-card-a11y-20261208` исключена из Vercel Preview в `apps/web/vercel.json`; деплой не запускался. PR #66 открыт в draft поверх #65; предыдущие PR #63–#65 остаются open draft. API, авторизация, роли, права, схема и бизнес-значения не менялись. Synthetic fixtures only. Full G0 — **NOT PASSED**; M2 Runtime — **BLOCKED**.

### CI note (2026-12-08)

For documentation head SHA `6e6189f144a0c89345d95d456f61daddae9f2776`, push run [47900043228](https://github.com/Simplkz/SIM/actions/runs/47900043228) ended as `startup_failure` before any job was created; GitHub rejected a retry with 403 (`This workflow run cannot be retried`). PR run [47899977993](https://github.com/Simplkz/SIM/actions/runs/47899977993) was still queued at the latest check. This is not counted as a test pass or a browser test failure; the successful test result remains the separate code SHA recorded above.
