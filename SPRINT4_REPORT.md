# Спринт 4 — SHA-256, SHA3-256 и окончательная проверка

Дата завершения (UTC): **2026-11-16**. **21/21 Must PASSED; 0 FAILED, 0 BLOCKED, 0 NOT_VERIFIED. Спринт 5 не начат.**

## Исходное состояние и сохранение

Перед продолжением 16 ноября были подтверждены 17 Must; оставались S4-HASH-4, S4-HASH-5, S4-IO-2, S4-TEST-4. Они закрыты фактическим полным SHA-256 и итоговой регрессией, не экстраполяцией. Успешный полный SHA3-256 от 12 ноября сохранён и не повторялся. Прерванные проверки 9 и 12 ноября UTC (последняя остановка — 13 ноября по МСК) не засчитаны успешными и сохранены.

Ранее, 12 ноября, создан локальный WIP-коммит **`bee0b29eadaf675e9305a6d1f83cd20bc63ee08a`**, 31 файл с кодом/тестами/документацией/оригинальными KAT. Окружения, данные, компиляторы и результаты запусков в него не включены. **При продолжении 16 ноября новые коммиты и push не выполнялись.** Последующие изменения отчётов и средств проверки не закоммичены.

Исходники SHA-256, SHA3-256, AES, режимов, padding и CSPRNG при завершении не менялись. Адаптированы только проверочные средства: последовательный запуск, раздельные пути доказательств, минимальный размер по m4, реальный внешний sha3sum и контроль остановки. Исходные документы требований не менялись.

## Реализация и криптографические проверки

Собственная SHA-256 следует FIPS 180-4: 64-байтные блоки, восемь 32-битных слов состояния, IV/K, расписание, Ch/Maj/Σ/σ, 64 раунда, padding и 64-битная длина. Собственная SHA3-256 следует FIPS 202: 1600-битное состояние, rate 1088/capacity 512, 24 раунда Theta/Rho/Pi/Chi/Iota, little-endian lanes, суффикс `0x06` и финальный `0x80`. Готовые библиотечные хеши в рабочем коде не используются.

Оба класса поддерживают update/digest/hexdigest/copy; повторный digest не изменяет состояние. Новый `dgst` читает бинарно по 65536 байт, поддерживает stdin/output, отклоняет аргументы шифрования; прежний output сохраняется при ошибках. Проверены границы padding/rate, разбиения, копии контекста, бинарные/пустые файлы, Unicode-пути, файловые алиасы, частичные сбои и реальные блокировки Windows.

В новой полной регрессии реально выполнены все **129 SHA-256 + 237 SHA3-256 ShortMsg/LongMsg** и **по 100×1000 итераций Monte Carlo** (100 ожидаемых внешних результатов каждого алгоритма). Источники: [оригинальные NIST CAVP-файлы и SHA-256](tests/vectors/nist/SOURCES.json). Область — целые байты согласно API. Независимые hashlib-реализации используются только в проверках.

## Внешняя совместимость

В сохранённой внешней проверке реально запускались `sha256sum`, **оригинальный `sha3sum -a 256` 1.05**, дополнительный `openssl dgst -sha3-256`. По четыре binary-случая, включая CR/LF и нулевые байты; для LF-безопасных входов отдельно проверены text-формат и исходная команда. Новая регрессия снова запускает внешние утилиты на коротких данных. Windows binary-маркер `*` и переводы stdout CRLF нормализуются проверяющим адаптером; формат CryptoCore с двумя пробелами/LF сохранён точно по m4. Это не замена внешней утилиты hashlib.

Уточнение происхождения большого SHA3-результата: его эталон в исходном полном прогоне — hashlib; отдельный sha3sum-отчёт проверял малые входы. Новых полных SHA3-прогонов 16 ноября не выполнялось. Неизменность общего большого файла подтверждена новым внешним `sha256sum`: [восстановление и проверка файла](verification/sprint4_resume_20261116.json). Его значение также совпало с конечной собственной SHA-256.

[Команды, версии, stdout/stderr](verification/sprint4_system_compatibility_final.json). Первый неудачный форматный адаптер сохранён в `verification/sprint4_system_compatibility.json`; причиной был Windows binary-маркер, а не ошибка алгоритма.

Portable Strawberry Perl 5.42.3.1 скачан после явного разрешения пользователя. Архив **304765269 байт**, SHA-256 **`6a081a811781c30aca51dbc036afd93092af91e3297901f02c17043795a10690`** совпал с [официальным manifest](https://strawberryperl.com/releases.json). Извлечены runtime/core-модули, Digest::SHA3 и штатный скрипт; компилятор не извлекался и не запускался. Всё внутри artifacts, без инсталляции, PATH/реестра/системных настроек. Locale C задан только дочерним процессам. [Toolchain и SHA-256 извлечённых файлов](verification/sprint4_sha3sum_toolchain.json); [официальный список модулей](https://strawberryperl.com/release-notes/5.42.3.1-64bit.html), [документация исходного sha3sum](https://metacpan.org/dist/Digest-SHA3/view/sha3sum).

## Производительность перед тяжёлой проверкой

Сохранённые независимые последовательные замеры **12 ноября** на 20 МиБ, без JIT (16 ноября они не повторялись; новое фактическое время полного SHA-256 приведено ниже):

| Алгоритм | Байты | Секунды | Байт/с | Предварительная оценка полного файла, с |
| :-- | --: | --: | --: | --: |
| sha256 | 20,971,520 | 84.8448 | 247175.1 | 4045.7 |
| sha3-256 | 20,971,520 | 65.8425 | 318510.3 | 3139.6 |

[Протокол, дисковое пространство, память пилота и порядок](verification/sprint4_completion_protocol.json). В пилоте 65537 байт проверен настоящий лимит Job Object 96 МиБ и отказ при выделении 192 МиБ. Свободного места было 71,802,122,240 байт. Новая оптимизация алгоритмов не выполнялась; прежние профили/замеры до и после разворачивания циклов сохранены отдельно.

## Реальный полный файл и память

**1 000 000 001 байт**, минимальное целое строго больше **1 ГБ = 10^9 байт**. В m4 указано ГБ, не ГиБ. Один новый файл с повтором bytes(range(256)) создан потоково и использован для обоих алгоритмов. Старый файл 1 073 741 825 байт и частичные результаты не менялись. [Metadata и эталоны](verification/sprint4_minimal_input.json).

| Алгоритм | Полностью обработано байт | Worker, с | Координатор, с | Peak working set, МиБ | Peak private commit, МиБ | Результат |
| :-- | --: | --: | --: | --: | --: | :-- |
| sha3-256 | 1,000,000,001 | 3067.803 | 3080.270 | 22.703 | 15.555 | PASSED |
| sha256 | 1,000,000,001 | 1690.534 | 1700.115 | 22.668 | 15.355 | PASSED |

Сумма времени обработки **успешных полных** workers: **4758.337 с**. Они выполнены без перекрытия: SHA3-256 — 12 ноября, SHA-256 — после восстановления 16 ноября. Старые прерванные попытки в эту сумму не включены. Интервалы начала/конца и команды сохранены в отдельных execution JSON. Worker-время включает полное чтение, собственное хеширование и независимое обновление hashlib в том же потоке; это не расчёт по меньшей выборке.

```text
SHA-256:  9e47f0af13e7ef049b193f9669280ed3bfb4f03e7d3ce2e90116b8bb66ffd5ff
SHA3-256: f90c8ad9529b574e731ae03db825b44d28c61b0f017af9569dc6c19affc482f4
```

Оба digest совпали с независимыми эталонами, рассчитанными при генерации и заново при полном чтении. [SHA-256](verification/stage2_large_sha256.json), [SHA3-256](verification/stage2_large_sha3-256.json). Состояние/хвост ограничены; весь файл не загружался в память. Проверен размер больше доступной **процессу** памяти под настоящим Job Object 96 МиБ, а не заявлено превышение всей RAM ноутбука. PSAPI учитывает полный рабочий набор, Job Object — private commit. Запрос предотвращения автоматического сна установлен и снят при обоих прогонах; постоянные настройки Windows не менялись.

## Итоговая регрессия и wheel

**85 тестов: 85 PASSED, 0 FAILED, 0 ERROR, 0 SKIPPED**. [JSON](verification/sprint4_final_wheel_tests.json), [лог](verification/sprint4_final_wheel_tests.log). Все 62 теста С1–С3 входят в свежие passed_ids. STS не запускался повторно: проверены сохранённые результаты и неизменность CSPRNG.

Новый wheel реально собран и установлен в отдельное окружение `artifacts/stage2/sprint4_final_packaging/venv`; полный набор выше исполнялся из установленного пакета. Проверены включение/байты исходников, 22 API-случая хешей, CLI stdout/output/ошибки и все пять AES-режимов. `pip check` успешен. [Отчёт wheel](verification/sprint4_final_packaging.json). SHA-256 wheel: `3f2e7f9362147c385a8d9cad202de307823f2ad2f88ce191ee75dabbdde99655`.

## Все 21 Must

Оригинал: [m4](requirements/sprints/m4.md). [Машиночитаемый реестр](verification/sprint4_requirements.json) содержит конкретные test IDs для каждой строки.

| ID | Реализовано / проверено | Статус | Доказательства |
| :-- | :-- | :-- | :-- |
| S4-STR-1 | Inherited Git, README, packaging, structure and prior sprint functionality | PASSED | [sprint4_final_wheel_tests.json](verification/sprint4_final_wheel_tests.json) |
| S4-STR-2 | src/cryptocore/hash; own SHA256/SHA3_256 and generated Python rounds | PASSED | [sprint4_final_wheel_tests.json](verification/sprint4_final_wheel_tests.json) |
| S4-STR-3 | README documents dgst, files, both algorithms and security properties | PASSED | [sprint4_final_wheel_tests.json](verification/sprint4_final_wheel_tests.json), [README.md](README.md) |
| S4-STR-4 | Setuptools includes all new modules; actual isolated wheel installation | PASSED | [sprint4_final_wheel_tests.json](verification/sprint4_final_wheel_tests.json), [sprint4_final_packaging.json](verification/sprint4_final_packaging.json) |
| S4-CLI-1 | Installed console entry point dispatches dgst | PASSED | [sprint4_final_wheel_tests.json](verification/sprint4_final_wheel_tests.json) |
| S4-CLI-2 | sha256/sha3-256, required input, explicit output and stdin | PASSED | [sprint4_final_wheel_tests.json](verification/sprint4_final_wheel_tests.json) |
| S4-CLI-3 | Ordinary dgst rejects key/mode/iv/encrypt/decrypt | PASSED | [sprint4_final_wheel_tests.json](verification/sprint4_final_wheel_tests.json) |
| S4-CLI-4 | Lowercase digest, two spaces, original path, LF | PASSED | [sprint4_final_wheel_tests.json](verification/sprint4_final_wheel_tests.json) |
| S4-HASH-1 | Own FIPS 180-4, IV/K, message schedule, 64 rounds, 64-bit length and padding | PASSED | [sprint4_final_wheel_tests.json](verification/sprint4_final_wheel_tests.json) |
| S4-HASH-2 | Own FIPS 202, 1600-bit sponge, rate 1088/capacity 512, 24 rounds and SHA3 suffix | PASSED | [sprint4_final_wheel_tests.json](verification/sprint4_final_wheel_tests.json) |
| S4-HASH-4 | Empty inputs through complete files of 1000000001 bytes | PASSED | [sprint4_final_wheel_tests.json](verification/sprint4_final_wheel_tests.json), [stage2_large_sha256.json](verification/stage2_large_sha256.json), [stage2_large_sha3-256.json](verification/stage2_large_sha3-256.json) |
| S4-HASH-5 | Bounded state/tail and file reads; measured full-run working set | PASSED | [sprint4_final_wheel_tests.json](verification/sprint4_final_wheel_tests.json), [stage2_large_sha256.json](verification/stage2_large_sha256.json), [stage2_large_sha3-256.json](verification/stage2_large_sha3-256.json) |
| S4-HASH-6 | Exactly 64 lowercase hex digits | PASSED | [sprint4_final_wheel_tests.json](verification/sprint4_final_wheel_tests.json) |
| S4-IO-1 | Binary file/stdin reads | PASSED | [sprint4_final_wheel_tests.json](verification/sprint4_final_wheel_tests.json) |
| S4-IO-2 | 65536-byte reads under a proven 96 MiB per-process limit | PASSED | [sprint4_final_wheel_tests.json](verification/sprint4_final_wheel_tests.json), [stage2_large_sha256.json](verification/stage2_large_sha256.json), [stage2_large_sha3-256.json](verification/stage2_large_sha3-256.json) |
| S4-IO-3 | Identical output-file and stdout bytes | PASSED | [sprint4_final_wheel_tests.json](verification/sprint4_final_wheel_tests.json) |
| S4-IO-4 | Filesystem/partial-write/replace errors, Windows locks, alias protection and output preservation | PASSED | [sprint4_final_wheel_tests.json](verification/sprint4_final_wheel_tests.json) |
| S4-TEST-1 | All selected original NIST byte-oriented ShortMsg/LongMsg/Monte Carlo response files | PASSED | [sprint4_final_wheel_tests.json](verification/sprint4_final_wheel_tests.json), [SOURCES.json](tests/vectors/nist/SOURCES.json) |
| S4-TEST-2 | Empty SHA-256/SHA3-256 inputs through API and CLI | PASSED | [sprint4_final_wheel_tests.json](verification/sprint4_final_wheel_tests.json) |
| S4-TEST-3 | Real sha256sum and original sha3sum, native binary/text output adaptation | PASSED | [sprint4_final_wheel_tests.json](verification/sprint4_final_wheel_tests.json), [sprint4_system_compatibility_final.json](verification/sprint4_system_compatibility_final.json), [sprint4_sha3sum_toolchain.json](verification/sprint4_sha3sum_toolchain.json) |
| S4-TEST-4 | Sequential full SHA3-256 then SHA-256 on the shared minimum >1 GB file | PASSED | [sprint4_final_wheel_tests.json](verification/sprint4_final_wheel_tests.json), [stage2_large_sha256.json](verification/stage2_large_sha256.json), [stage2_large_sha3-256.json](verification/stage2_large_sha3-256.json) |

Should `--output` и лавинный тест подтверждены. Библиотечная альтернатива SHA3 не выбиралась. Полный дополнительный Could-бенчмарк системных утилит на нескольких размерах не заявляется выполненным; это не незакрытый Must.

## Повторение и оставшиеся вопросы

Команды bootstrap, раздельных больших проверок, STOP, wheel и аудита находятся в [TESTING.md](TESTING.md). Повторять успешно завершённые тяжёлые проверки без диагностической причины не нужно: регрессия проверяет metadata и привязку к исходникам. Скрипты отказываются перезаписывать готовые результаты. Для нового эксперимента использовать отдельные пути и заранее архивировать прежние результаты.

**Незакрытых Must С4 нет. Спринт 4 готов к приёмке. Спринт 5 не начат.**
