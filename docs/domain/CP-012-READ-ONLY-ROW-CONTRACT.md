# CP-012a3 — общий контракт строк CSV/XLSX (synthetic-only)

**Статус:** GitHub Actions PASS в отдельной feature-ветке поверх CP-012a2; полный G0 остаётся **NOT PASSED**.

## Сравнение прежних контрактов

| Свойство | CSV до CP-012a3 | XLSX до CP-012a3 |
|---|---|---|
| Строка | CsvRecord(record_number, values: tuple[str, ...]) | XlsxRow(row_number, cells: tuple[XlsxCell, ...]) |
| Заголовки | CsvTable.headers отдельно от data rows | Строка 1 идёт первой в итератор |
| Ячейки | Только строки; пустое поле было "" | Типы empty/text/number/boolean/date/error/formula |
| Формулы | Формулоподобное содержимое — инертная строка | Формула — отдельный kind, значение и кэшированный результат не выдаются |
| Ошибки | record_number и column_number | row_number, без общего контракта столбца |

## Новый read-only контракт v1

- Оба parser используют ReadOnlyCell(kind, value), ReadOnlyRow(row_number, cells) и ReadOnlyParseError(code, row_number, column_number). Версия задана READ_ONLY_ROW_CONTRACT_VERSION = "1.0".
- Нумерация строк и столбцов начинается с 1. Для CSV row_number — номер CSV-записи исходного потока; для XLSX — номер строки листа.
- Общие виды ячеек: empty, text, number, boolean, date, error, formula. CSV намеренно не угадывает типы: непустые поля, включая значения вроде 0012 и =1+1, остаются text; пустое поле становится empty/null. XLSX сохраняет тип исходной ячейки; формула становится formula/null, без вычисления или принятия кэшированного результата.
- Заголовки в обоих форматах должны быть текстовыми, непустыми и уникальными после trim + case-fold. Исходное написание заголовков сохраняется. Ошибки имеют одинаковые code/row_number/column_number, не содержат значения ячейки; record_number остаётся compatibility alias для CSV-потребителей.
- Намеренно сохраняется разница представления таблицы: CSV возвращает заголовки отдельно, а CsvTable.records содержит только строки данных; XLSX итератор включает строку заголовка как ReadOnlyRow(row_number=1). Это не скрытая унификация — она зафиксирована до подключения любого потребителя.

Переход CSV records[].values → records[].cells является явным изменением внутреннего, ещё не слитого synthetic parser contract. Существующего доменного импорта или production-потребителя нет. Старые имена CsvRecord/CsvParseError и XlsxRow/XlsxCell/XlsxParseError сохранены как aliases, но CSV строковые значения теперь доступны через cell.value.

## Сохранённые ограничения

CSV- и XLSX-лимиты по-прежнему обязательны и задаются вызывающей стороной; production defaults не добавлены. XLSX ZIP/XML preflight, проверка CRC/структуры и shared-string индексов, запрет активного содержимого/внешних связей, явный выбор видимого листа и read-only обработка сохранены. Upload, файловое хранение, API, доменное сопоставление/импорт и реальные файлы не добавлены. 100k строк остаются целью синтетического stress-теста, а не production-лимитом.

## Синтетическое покрытие

CSV и XLSX тестируют общий тип строки/ячейки, заголовки, пустые ячейки, формулы и ошибки некорректных строк с одинаковыми полями позиции и без эхо-содержимого. Предыдущая проверенная база PR #14: API [run 42262769562](https://github.com/Simplkz/SIMA/actions/runs/42262769562) и Web [run 42262769615](https://github.com/Simplkz/SIMA/actions/runs/42262769615) прошли на предшествующем CP-012a2 head. На implementation commit 8e8e43c268f7a23b0b0b8b188267e32583fe68af GitHub-hosted API [run 42266860016: PASS](https://github.com/Simplkz/SIMA/actions/runs/42266860016): committed lock/export, loopback-only Compose, ephemeral PostgreSQL migration cycle, readiness и 121/121 synthetic unit/API/SQL tests. Benchmark: rows=100001, archive_bytes=1242334, elapsed_ms=27566.0, peak_traced_bytes=14401484; это CI-замер, не production-лимит. Web [run 42266860168: PASS](https://github.com/Simplkz/SIMA/actions/runs/42266860168): Chromium installation, TypeScript, Playwright 4/4 (16.3 s), Next.js production build. Проверки запускались только в GitHub Actions; локального клонирования не было.
