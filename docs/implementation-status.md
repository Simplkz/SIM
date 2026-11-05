# SIMA — статус реализации

**Дата:** 2026-11-05  
**Репозиторий:** `Simplkz/SIMA` (private)  
**Ветка:** `codex/sima-foundation-20261105`  
**Источник content snapshot:** `Simplkz/CostPilot` branch `codex/sima-foundation-20261105`, commit `22174943367aca3104a0e0ede43b4b475792382c`.  
**Перенос:** SIMA-only документы и минимальный API; полная история CostPilot и legacy-приложение не копируются.

## Подтверждено
- Владелец поручил продолжать CP-001–003, записать G0 с открытыми рисками и принять CP-005 defaults; решение оформлено в `docs/decisions/G0-CP005-OWNER-RECORD-2026-11-05.md`.
- Limited GO распространяется только на код и проверки с synthetic fixtures в GitHub feature branch. Полный G0 для клиентских данных, пилота и production не пройден.
- Владелец подтвердил первичный сегмент и границы R1 CP-001, а также целевое направление модульного монолита CP-003 (Next.js/TypeScript, FastAPI/Python, PostgreSQL/Alembic, worker для длительных задач) 2026-11-05.
- Провайдер и hosted-инфраструктура не выбраны; владелец сообщил, что специалисты для CP-002 пока не назначены. G0 остаётся BLOCKED.
- Владелец утвердил название SIMA, создал отдельный private GitHub repository и разрешил подключённой интеграции запись.
- Blueprint из `docs/blueprint/` перенесён из CostPilot без удаления оригиналов.
- Работа ведётся в отдельной feature-ветке; `main`, staging и production не изменялись.
- CostPilot остаётся отдельным legacy-источником возможного выборочного повторного использования; схема и данные не переносились.

## Реализовано
- FastAPI-каркас `apps/api`: liveness, readiness (пока всегда 503, так как DB connectivity probe не реализован), валидируемые env settings, серверный request ID и защитные HTTP-заголовки. БД, Auth, tenant-контекст, audit и бизнес-операции отсутствуют.
- Python runtime закреплён на 3.14.10; FastAPI 0.161.1 и Uvicorn 0.54.0 зафиксированы напрямую.
- `uv.lock` содержит транзитивные версии и artifact hashes; `requirements.txt` — сгенерированный hash-pinned export.
- GitHub Actions содержит read-only lock/API workflow.
- План domain contracts для каталога, поставщиков и tenant/legal entity boundaries: `docs/domain/catalog-supplier-contracts.md`. Это проект документации, не схема/код.
- Root `.gitignore` закрывает Python-кэши, окружения, локальные базы и env-файлы.

## Источник-проверки до переноса
- Lock-generation GitHub Actions в CostPilot run **42004055211: PASS**, оба ASGI теста прошли.
- Итоговый read-only lock/API run в CostPilot **42004608929: PASS**: `uv lock --check`, `uv sync --locked`, сравнение экспортированного `requirements.txt`, **2/2 теста**.
- Первая read-only попытка **42004413768: FAIL** только на сравнении пути файла в автогенерируемом заголовке; unit-тесты не запускались в этом прогоне. Ошибка исправлена, итоговый прогон выше прошёл.

## Проверка в новом репозитории
GitHub Actions [run 42006671690: PASS](https://github.com/Simplkz/SIMA/actions/runs/42006671690) на импорте commit `bc698f5a3eae0b44246423671f000ac505c11b4a`: `uv lock --check`, `uv sync --locked`, hash-export comparison и **2/2 ASGI tests** прошли.
Повторный run [42006932642: PASS](https://github.com/Simplkz/SIMA/actions/runs/42006932642) на commit `6cbdbf35f3b5236d26ead9ac1db029ba7e950fa2` также прошёл после синхронизации API README; те же lock/export проверки и **2/2 теста** успешны.
Оба прогона использовали GitHub-hosted Linux runner и Python 3.14.10. Это проверка API-каркаса и lock, не доменной схемы или production.

## Не завершено
- CP-001: сегмент/R1 подтверждены владельцем; остаются source of truth, 2–3 метрики пользы и проверенные ожидаемые результаты трёх кейсов.
- CP-002: проверяющие пока не назначены; нужны владелец данных, юрист РК и бухгалтер/налоговый специалист, подтверждение регионов/обработчиков и retention.
- CP-003: архитектурное направление принято владельцем; технический ADR, provider quote, стоимость/SLA, backup/RPO/RTO и ответственный за поддержку ещё не подтверждены.
- Полный G0 для пилота/реальных данных не пройден. Действует ограниченное owner-разрешение на синтетическую разработку; не подключать реальных клиентов, provider, staging/production или внешнюю AI-обработку.
- Технические defaults CP-005 приняты в решении владельца; они ещё не реализованы. Внешняя проверка legal registration fields и retention остаётся открытой.
- Нет пользовательских API-операций, базы данных, авторизации, worker, файлового хранилища, платежей или внешнего AI.
- CI/Preview не означает production readiness. Legacy-файлы не удалялись.

## Следующий этап
Запись владельца по CP-001–003/G0 и CP-005 находится в `docs/decisions/G0-CP005-OWNER-RECORD-2026-11-05.md`. CP-001 segment/R1 и CP-003 target direction подтверждены, но метрики/экспертная проверка контрольных кейсов и инфраструктурные факты остаются открыты. CP-002 не имеет квалифицированных проверяющих; действует synthetic-only режим. Следующий шаг по blueprint — завершить CP-004 (env/config/readiness/security contracts/CI), затем CP-005 migrations; CP-006 auth зависит от выбора OIDC provider. G0 для клиентских данных/пилота/production остаётся NOT PASSED.
