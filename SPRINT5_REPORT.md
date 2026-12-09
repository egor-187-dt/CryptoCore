# Спринт 5 — HMAC-SHA256: реализация и приёмка

Дата завершения: 2026-11-20 UTC. **21/21 Must PASSED; 0 FAILED, 0 BLOCKED, 0 NOT_VERIFIED.** Should S5-CLI-4 (`--verify`) также PASSED. Три Could AES-CMAC не выбраны. Спринт 6 не начат; коммит и push не выполнялись, HEAD остаётся `55e390b8c8308cefde39d894900907910c348bdd`.

## Реализованные компоненты

`cryptocore.mac.HMAC` реализует RFC 2104 поверх собственной SHA256. Ключ длиннее 64 байт сначала хешируется; короткий дополняется нулями. Внутреннее и внешнее состояния инициализируются `ipad=0x36` / `opad=0x5c`. API: update(bytes), digest(), hexdigest(), copy(), verify(bytes). Digest не меняет состояние; можно продолжить update. Ключи 0/1/16/31/32/63/64/65/100/131/1024 байт проверены независимо. Готовый библиотечный HMAC в рабочем вычислении не используется; из него импортирован только compare_digest.

`dgst` поддерживает --hmac, обязательный явно переданный hex --key, --output и --verify. HMAC по умолчанию выбирает sha256; обычный dgst по-прежнему требует --algorithm и не принимает ключ. SHA3 в HMAC и аргументы шифрования отклоняются. Формат HMAC — 64 строчных hex, один пробел, исходный путь, LF. Обычный хеш сохраняет два пробела. Проверка читает полный тег из UTF-8 записи (BOM/пробелы/верхний регистр допустимы), имя игнорируется. Лимит записи 1 МиБ; усечённые теги не принимаются. --verify и --output взаимоисключающие. Успех — код 0 и `[OK] HMAC verification successful`; несовпадение/IO — 1, ошибки аргументов — 2. Вход обрабатывается бинарно по 65536 байт; используется прежняя атомарная публикация.

## Фактические тесты и эталоны

Первый отдельный запуск С5: **18 PASSED**, 0 FAILED/ERROR/SKIPPED, 14.534 с. [JSON](verification/sprint5_functional.json), [лог](verification/sprint5_functional.log). Он предшествовал завершению отдельной тяжёлой проверки и не выдаётся за полную приёмку.

Финальная полная регрессия С1–С5 реально выполнена **из отдельно установленного wheel**: **104 PASSED, 0 FAILED, 0 ERROR, 0 SKIPPED**, 138.297 с. Все прежние 85 test IDs входят в новый passed_ids. [JSON](verification/sprint5_wheel_tests.json), [лог](verification/sprint5_wheel_tests.log). Повторены AES KAT, режимы, PKCS#7, OpenSSL в обоих направлениях, CSPRNG, NIST SHA KAT и Monte Carlo, прежний CLI и новые HMAC-проверки. 366 SHA Short/Long-векторов и по 100×1000 Monte Carlo пройдены. Прежний NIST STS и гигабайтные хеш-прогоны не повторялись; проверена сохранённая доказательная база.

Новые независимые проверки: 154 сочетания границ ключа/сообщения, 80 случайных воспроизводимых разбиений update, 12 CLI сочетаний ключей/сообщений. Отдельно проверены пустые данные/ключ, snapshots/copy/update после digest, строгие типы, верхний/нижний hex, бинарные/Unicode пути, stdin, реальный файл 65537 байт с несколькими чтениями. Неверный ключ, изменение одного бита, повреждённый MAC и усечённые/некорректные записи отклонены. Пропущенные аргументы, несовместимые флаги, отсутствующие файлы, директории, hardlink-алиасы и инъекции частичного чтения/fsync/replace не повредили данные. В тесте сравнения helper получает именно binary-теги, его результат управляет verify; статистических обещаний о постоянном времени всего Python-кода нет.

## RFC 4231

Официальные источники: [RFC 2104](https://www.rfc-editor.org/rfc/rfc2104.txt), [RFC 4231](https://www.rfc-editor.org/rfc/rfc4231.txt). Исходные bytes получены по HTTPS; ожидаемые значения извлечены из hex-полей RFC, не вычислены проверяемой реализацией. [Fixture, URL и SHA-256](tests/vectors/rfc4231_hmac_sha256.json), воспроизводимый парсер — tools/prepare_hmac_vectors.py. C11 учтён: случаи 1–4 находятся в разделах 4.2–4.5, не все в 4.2.

| Случай | Раздел | Ключ, байт | Данные, байт | Что сравнивается | Статус |
| :-- | :-- | --: | --: | :-- | :-- |
| 1 | 4.2 | 20 | 8 | полный тег 256 бит | PASSED |
| 2 | 4.3 | 4 | 28 | полный тег 256 бит | PASSED |
| 3 | 4.4 | 20 | 50 | полный тег 256 бит | PASSED |
| 4 | 4.5 | 25 | 50 | полный тег 256 бит | PASSED |
| 5 | 4.6 | 20 | 20 | 128-битный префикс | PASSED |
| 6 | 4.7 | 131 | 54 | полный тег 256 бит | PASSED |
| 7 | 4.8 | 131 | 152 | полный тег 256 бит | PASSED |

Для случая 5 RFC публикует только 128-битный префикс. Сравнивается этот префикс собственного полного тега; дополнительно полный тег сверяется с независимым HMAC. Функция и CLI возвращают/проверяют только полный 256-битный тег. Случаи 6 и 7 используют ключи 131 байт и покрывают предварительное хеширование длинного ключа.

## Большой HMAC-файл, время и память

Пилот **1,048,576 байт**: 2.344985 с, 447156.8 байт/с; пик working set 22.910 МиБ. Предварительная оценка полного прогона 225.119 с зафиксирована **до** запуска. [Пилот](verification/sprint5_memory_pilot.json), [протокол](verification/sprint5_memory_protocol.json).

Затем полностью обработан один файл **100,663,297 байт** собственной HMAC-SHA256 и общим digest_input/publish_text. Это настоящий отдельный HMAC-прогон, не повтор SHA-теста и не экстраполяция. Рабочему процессу Windows Job Object до чтения установлено **64 МиБ** committed memory; файл превышает доступную этому процессу память. Отдельная попытка выделить 128 МиБ отклонена MemoryError. Это ограничение процесса, а не утверждение о размере всей физической RAM ноутбука. Файл подготовлен потоково по 1 МиБ, правило `bytes(range(256))` с повтором; используется публичный ключ RFC 4231 из 131 байта 0xaa.

- Фактическое время обработки: **198.853375 с**; координатор: 200.094 с.
- Пик working set: **23,773,184 байт (22.672 МиБ)**.
- Пик private commit: **15,196,160 байт (14.492 МиБ)**.
- Чтений: 1537; максимальная порция 65536 байт, максимальный хвост 1 байт.
- SHA-256 файла: `0950ed8ab82ba8d359c35cfed7c1700236616dcb6ac0eda8248c98bd7146a173`.
- HMAC: `93e79493dddf7390d6e3597cf28bb3081137375d961459c15e7425d61b17cb56` — **совпал с независимым библиотечным HMAC**.
- Реальные исходные файлы привязаны SHA-256 к результату. Полная регрессия проверяет эту привязку без повторного тяжёлого запуска.

Пиковая память полного прогона сопоставима с пилотом при росте входа в 96 раз. Временный запрос предотвращения автоматического сна установлен и снят; системные настройки не менялись. Файл и worker-лог находятся в artifacts/sprint5_20261120/memory/full/. [Полный результат](verification/sprint5_memory.json). Это измерение API HMAC и общего файлового workflow; реальный установленный CLI отдельно проверен на коротких/многопорционных файлах.

## Установленный wheel и документация

Свежий wheel `artifacts\stage2\sprint5_packaging\wheels\cryptocore-0.1.0-py3-none-any.whl`, 28540 байт, SHA-256 `8bd45292d0eaa80f8d9bf436cd8080c7242aaa463a63a0893c7d3e94ecaf503c`. Он установлен в отдельный venv; pip check успешен, все исходники архива побайтово совпали с workspace. Дополнительные smoke-проверки: 22 hash API, 15 HMAC API, 6 hash CLI, 6 HMAC CLI и все пять AES-режимов. Теги/проверка/отказы от подмены реально вызваны установленным console entry point. [Команды и результаты](verification/sprint5_packaging.json).

Новые PowerShell-примеры README реально выполнены: stdout, запись MAC и успешная проверка, код 0. [Доказательство](verification/sprint5_readme_examples.json). Команды полного повторения и ограничения среды — в [TESTING.md](TESTING.md). Большие данные и сторонние бинарники не являются runtime-зависимостями HMAC.

## Все 21 Must

Оригинал [m5.md](requirements/sprints/m5.md) не изменялся. Приоритет --verify остаётся Should; он реализован, поскольку нужен Must IO-2 и TEST-2..4. [Машиночитаемый реестр с конкретными test IDs](verification/sprint5_requirements.json).

| ID | Реализованное поведение | Статус | Фактическое доказательство |
| :-- | :-- | :-- | :-- |
| S5-STR-1 | Prior 85 test IDs all passed again; isolated wheel retains prior APIs/CLI | PASSED | [sprint5_wheel_tests.json](verification/sprint5_wheel_tests.json), [sprint5_packaging.json](verification/sprint5_packaging.json) |
| S5-STR-2 | cryptocore.mac.HMAC plus bounded MAC record IO in installed package | PASSED | [sprint5_wheel_tests.json](verification/sprint5_wheel_tests.json) |
| S5-STR-3 | README describes generation, verification, secret keys and HMAC security | PASSED | [sprint5_wheel_tests.json](verification/sprint5_wheel_tests.json), [README.md](README.md) |
| S5-CLI-1 | dgst --hmac dispatches own HMAC-SHA256 | PASSED | [sprint5_wheel_tests.json](verification/sprint5_wheel_tests.json) |
| S5-CLI-2 | Required explicit even-length hex key, variable length; no key in ordinary dgst | PASSED | [sprint5_wheel_tests.json](verification/sprint5_wheel_tests.json) |
| S5-CLI-3 | 64 lowercase hex digits, one space, input path, UTF-8/LF | PASSED | [sprint5_wheel_tests.json](verification/sprint5_wheel_tests.json) |
| S5-MAC-1 | RFC 2104 construction calls own SHA256; library only compares tags | PASSED | [sprint5_wheel_tests.json](verification/sprint5_wheel_tests.json) |
| S5-MAC-2 | Hash keys longer than 64 bytes; zero pad short keys | PASSED | [sprint5_wheel_tests.json](verification/sprint5_wheel_tests.json) |
| S5-MAC-3 | Inner/outer hashes with 0x36/0x5c pads, snapshot digest | PASSED | [sprint5_wheel_tests.json](verification/sprint5_wheel_tests.json) |
| S5-MAC-4 | Variable bytes key including empty, 16/64/100/131/1024 bytes | PASSED | [sprint5_wheel_tests.json](verification/sprint5_wheel_tests.json) |
| S5-MAC-5 | Bounded state and 65536-byte file reads | PASSED | [sprint5_wheel_tests.json](verification/sprint5_wheel_tests.json), [sprint5_memory.json](verification/sprint5_memory.json) |
| S5-IO-1 | Binary file/stdin chunks using shared digest_input | PASSED | [sprint5_wheel_tests.json](verification/sprint5_wheel_tests.json) |
| S5-IO-2 | Bounded UTF-8/BOM expected-record parsing; full hex tag, filename ignored | PASSED | [sprint5_wheel_tests.json](verification/sprint5_wheel_tests.json) |
| S5-IO-3 | Atomic HMAC record publication; preserve source/output on errors | PASSED | [sprint5_wheel_tests.json](verification/sprint5_wheel_tests.json) |
| S5-TEST-1 | RFC 4231 cases 1-7 from official hex fields; case 5 is explicitly a prefix check | PASSED | [sprint5_wheel_tests.json](verification/sprint5_wheel_tests.json), [rfc4231_hmac_sha256.json](tests/vectors/rfc4231_hmac_sha256.json) |
| S5-TEST-2 | Generate then verify same MAC, exit 0 and explicit success | PASSED | [sprint5_wheel_tests.json](verification/sprint5_wheel_tests.json) |
| S5-TEST-3 | A one-bit input change fails verification, exit 1 | PASSED | [sprint5_wheel_tests.json](verification/sprint5_wheel_tests.json) |
| S5-TEST-4 | Wrong key and corrupted full tag fail; binary compare_digest is exercised | PASSED | [sprint5_wheel_tests.json](verification/sprint5_wheel_tests.json) |
| S5-TEST-5 | 16/64/100 byte keys plus boundary keys independently verified | PASSED | [sprint5_wheel_tests.json](verification/sprint5_wheel_tests.json) |
| S5-TEST-6 | Empty message/file, including empty-key API | PASSED | [sprint5_wheel_tests.json](verification/sprint5_wheel_tests.json) |
| S5-TEST-7 | Actual complete 100663297-byte HMAC under enforced 64 MiB process limit | PASSED | [sprint5_wheel_tests.json](verification/sprint5_wheel_tests.json), [sprint5_memory.json](verification/sprint5_memory.json), [sprint5_memory_protocol.json](verification/sprint5_memory_protocol.json) |

## Сохранность, ограничения и готовность

117 прежних файлов требований, результатов и криптографических модулей побайтово сохранены. AES/CSPRNG/padding/режимы/SHA-256/SHA3-256 и исходные m1–m8 не менялись; общий digest_input/publish_text также сохранён. Из рабочего кода расширен dgst, добавлены mac и mac_io. [Контроль сохранности](verification/sprint5_preservation.json). Все исходные рабочие данные остаются локально; коммит/push не создавались.

Обнаруженные особенности уточнены в реализации и тестах: HMAC имеет один пробел в формате, исходный digest — два; пример S5-TEST-2 без алгоритма требует HMAC-default sha256; явно пустой путь --verify обязан ошибаться, не переключаться на генерацию. Вспомогательные инструменты не перезаписывают прежние результаты. Отдельных ошибок в полной регрессии не осталось.

**Спринт 5 принят по всем 21 Must. Предыдущие 78 Must сохранены; накопленно С1–С5 — 99/99. Этап 2 (С4–С5) — 42/42 Must.** Незакрытых требований С5 нет. База для С6 готова; до его реализации остаются ранее зафиксированные вопросы C05/C14/C16/C18 (nonce, большие AAD, OpenSSL и контракт Encrypt-then-MAC). В этом задании они не реализуются и не закрываются предположением. AES-CMAC и Спринты 6–8 не начинались.


## Датированное уточнение — 2026-11-25

Исходный текст выше сохранён как состояние до публикации. С4 опубликован коммитом55e390b8c8308cefde39d894900907910c348bdd,С5 —720cc74f13949c01de9aeea7dd9fac0b2ab05e80. Утверждения выше о HEAD55e390 и отсутствии commit/push исторические. Текущий HEAD720cc74; С6 незакоммичен. Новые результаты: [SPRINT6_REPORT.md](SPRINT6_REPORT.md), [PROGRESS_CHECKPOINT.md](PROGRESS_CHECKPOINT.md). Старые криптографические результаты не подменялись новыми запусками.
