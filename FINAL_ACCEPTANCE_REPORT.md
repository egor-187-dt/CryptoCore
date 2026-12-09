# Итоговая приёмка CryptoCore: Спринты1–8

## Контрольная приёмка после паузы — 2026-12-09

Свежая полная регрессия нового установленного wheel1.0.0: **168 PASSED, 0 FAILED, 0 ERROR, 0 SKIPPED; 419.146063 с**. Покрытие: **1237/1239 строк = 99.83857950%; 350/352 ветвей = 99.43181818%**, все35 рабочих модулей, исключённых строк0. Подтверждены172/172 Must,20/20 Should,1/7 Could по C18/C19/C25. Криптографические алгоритмы не менялись.

Первый свежий прогон показал165 PASSED/3 FAILED: все три отказа относились к историческому SHA verification/README.md. Оригинальный файл восстановлен побайтово, актуальное руководство сохранено как verification/RELEASE_V1_GUIDE.md; тесты не ослаблялись. После трёх успешных целевых проверок выполнен этот полный повтор. Предыдущий неуспешный протокол сохранён.

63 расхождения CRLF/LF исправлены на уровне Git index и .gitattributes без изменения измеренных рабочих байтов. Две независимые сборки из выгрузок index дали одинаковый SHA256: `7bcadec1021ce80db4f90a0ad6fe746d7e4b482252aad02f7f63630d5fd2fc23`. Содержимое всех файлов wheel совпадает с принятой сборкой1.0.0 от30 ноября; отличается упаковочный ZIP timestamp. Оригинальные журналы/суммы сохранены.

Актуальные [тесты](verification/sprint8_tests_resume_20261209_final.json), [покрытие](verification/sprint8_coverage_resume_20261209_final.json), [воспроизводимые сборки](verification/release_v1_repro_20261209b.json), [план и примечания релиза](RELEASE_NOTES_v1.0.0.md). Всё ниже — датированные предыдущие состояния, не новые запуски9 декабря.

## Релиз1.0.0 — актуальная проверка

Новая полная регрессия установленного wheel1.0.0: **168 PASSED,0 FAILED,0 ERROR,0 SKIPPED за 762.363776с**. Покрытие всех35 рабочих модулей: **строки 1237/1239=99.83857950%; ветви 350/352=99.43181818%**, исключённых строк0. Все166 прежних test IDs сохранены; добавлены два теста версии и обезличивания. Подтверждены172/172 Must,20/20 Should,1/7 Could по согласованным C18/C19/C25.

[Релиз и фактические команды](RELEASE_V1_REPORT.md), [новый журнал](verification/sprint8_tests_release_v1.json), [новое покрытие](verification/sprint8_coverage_release_v1.json), [приёмка1.0.0](verification/release_v1_acceptance.json), [каждое требование](verification/release_v1_requirements.json), [происхождение доказательств](PRIVACY_PROVENANCE.md).

Ниже сохранены результаты и описания предрелизного С8/0.3.0. Его166 тестов и старые показатели не выдаются за новый запуск1.0.0. Исторические измерения не исправляются задним числом; raw-оригиналы и их SHA сохранены вне Git, публикационные копии имеют отдельные SHA. Длительные STS/гигабайтные SHA/1M PBKDF2 не повторялись: проверены сохранённые результаты и неизменённые вычислительные зависимости.

2026-11-30 UTC. Реализация учебного проекта завершена **по согласованным техническим контрактам**: **172/172 Must,20/20 Should PASSED**. Дополнительно1/7 Could (S4-TEST-6); остальные6 сознательно не выбраны/NOT_VERIFIED. Все199 исходных ID/приоритетов/полных описаний/подпунктов сохранены. С8:24/24 Must,6/6 Should. Исходные9 документов не изменены.

Новая финальная регрессия из отдельно установленного wheel: **166 PASSED, 0 FAILED, 0 ERROR, 0 SKIPPED; 404.497299 с**; все151 прежних метода прошли,15 добавлено. C25: строки **1237/1239 = 99.83857950%**, ветви **350/352 = 99.43181818%**,все35 модулей/CLI/IO включены,исключений0. Полный результат: [FINAL_TEST_REPORT.md](FINAL_TEST_REPORT.md),[test IDs](verification/sprint8_tests_final.json),[покрытие](verification/sprint8_coverage_final.json). Пройденные подслучаи/KAT не смешиваются с числом методов.

## Статусы по спринтам

| Спринт | Must PASSED/всего | Should PASSED/всего | Could PASSED/всего |
| --: | --: | --: | --: |
|1|16/16|3/3|0/1|
|2|19/19|2/2|0/0|
|3|22/22|2/2|0/0|
|4|21/21|2/2|1/2|
|5|21/21|1/1|0/3|
|6|27/27|1/1|0/0|
|7|22/22|3/3|0/1|
|8|24/24|6/6|0/0|
|Всего|172/172|20/20|1/7|

## Независимые доказательства

Вновь выполнены NIST AES/SP800-38A,2250 GCM CAVP,KAT366 SHA256/SHA3 и Monte Carlo,RFC4231,RFC7914 оба полных вектора. Проверены OpenSSL enc,настоящий EVP двунаправленно,openssl kdf SHA256,sha256sum/штатныйsha3sum,hashlib/hmac/PyCryptodome как независимые эталоны. Полные параметры/версии/счётчики в FINAL_TEST_REPORT.md и final JSON.

Повторно **проверены сохранённые доказательства**, а не запущены заново: официальный STS2.1.2 (100МБ,15 семейств/188 подтестов); SHA256/SHA3 на файлах1000000001 байт; HMAC/GCM96МиБ+1 под лимитом64МиБ; PBKDF2/DK32 с10k,100k,1M итераций. SHA вычислительных зависимостей совпадают; новые изменения IO/CLI их не затрагивают. Эти результаты явно отделены от нового прогона166 методов.

## Криптографический аудит и исправления

Проверены все35 рабочих модулей: потоковая обработка,PKCS#7,границы длины,inc32,32-битный счётчик KDF,CSPRNG. Для тегов используется compare_digest. GCM/EtM не предоставляют plaintext до аутентификации. GCM проверяет стабильный снимок ciphertext, поэтому последующее изменение исходного файла не подменяет проверенные данные. Атомарная публикация и обработчики ошибок сохраняют прежний output; временные ресурсы закрываются.

Собственные SHA/HMAC/KDF/GCM не заменены библиотеками; PyCryptodome используется только AES-блоком. Границы целых проверены в API/тестах. C-специфичные ошибки сторонней native-библиотеки не считаются полностью проверенными внутренним Python-аудитом.

1. Короткий write старого file_io мог опубликовать неполный ciphertext. Добавлена проверка записи на всех трёх фазах. Воспроизведение дефекта и успешные повторные проверки сохранены.
2. argparse root/dgst мог повторить ключ в сообщении об invalid/unknown argument. Добавлен безопасный parser. Четыре воспроизведения с публичным sentinel и финальные проверки сохранены. Derive уже имел защищённую диагностику и не менялся.

Алгоритмы,форматы и32 остальных runtime-файла сохранены. Три старых evidence-теста допускают только конкретные изменения fingerprints file_io/dgst, сохраняя прежний hash через baseline; новый AST-тест подтверждает минимальность изменений. Отрицательные результаты до исправлений и ошибка адаптера benchmark не удалены. Финальный счётчик включает только окончательный полный прогон. Подробный [аудит](verification/sprint8_security_audit.json),[сохранность](verification/sprint8_preservation.json).

## Нормативные основания и согласованные расхождения

- AES128/FIPS197, обычные режимы/SP800-38A; SHA256/FIPS180-4,SHA3/FIPS202,HMAC/RFC2104 и4231. Проверка KAT не является сертификацией.
- GCM/[SP800-38D](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-38d.pdf): §5.2.1.1 — ограничения длин,§6 — GF/GHASH/GCTR/inc32,§7 — операции,§8 — уникальность IV и бюджет вызовов. API проверяет длины/блоки, CLI генерирует nonce12. Учёт всех вызовов и повторов между процессами остаётся обязанностью приложения; отсутствие повторов не доказано случайной выборкой.
- C18: сохранены Ke16/Km32/tag32 и канонические domain/mode/IV/длины/C/AAD. Это расширяет буквальный MAC(C∥AAD), а не имитирует совместимость. Границы полей однозначны, IV аутентифицируется. Конструкция не key-committing при неверном только Ke и правильном Km. См.SPRINT6_CONTRACTS.md/ENCRYPT_THEN_MAC.md.
- C19: PBKDF2-HMAC-SHA256 по RFC8018§5.2, оба опубликованных SHA256-вектора [RFC7914§11](https://www.rfc-editor.org/rfc/rfc7914.html#section-11) вместо несовместимого SHA1-источника RFC6070. Это явное уточнение S7/S8-TEST-2, а не прохождение SHA1-векторов. Default100000 и диапазон1…1000000 подтверждены пользователем;2M не обязателен.
- C25: пользователь согласовал строго>90% строк **и** >90% ветвей всех модулей, а не все возможные пути. Ограничения очистки Python/argv/секретного stdout сохранены. См.SPRINT8_CONTRACTS.md.
- C05/C14/C16/C22/C24: nonce12∥C∥tag16; явный --iv означает raw C∥tag, без угадывания. Большой AAD — через API. OpenSSL enc не поддерживает GCM ([документация](https://docs.openssl.org/3.5/man1/openssl-enc/)), поэтому используется настоящий EVP. Поддерживается AES128; CMAC отложен. Оригиналы с ошибочными примерами не переписаны.

Эти уточнения нужно предъявить преподавателю. Если он требует буквальные противоречивые формулы/векторы, потребуется его отдельное решение. Технических блокеров в рамках утверждённых пользователем контрактов нет.

## Ограничения

Это учебный внутренний аудит, не профессиональная независимая экспертиза. Нет доказательства constant-time всей Python-реализации или гарантированного стирания str/bytes/argv. Пароль и ключ в CLI argv/истории и обязательный key stdout видимы ОС/терминалу. Нет реестра nonce,replay-защиты или универсального контейнера парольного шифрования. One-shot API расходуют память пропорционально входу/результату; для больших данных нужны потоковые объекты. Сбои ОС/питания,привилегированный доступ и гарантированное стирание диска не покрываются. Проверены Windows11/Python3.14.0; Linux/macOS только документированы. Пакет не использует локальные исторические артефакты, но полный исследовательский аудит требует их отдельно передать.

## Установка и демонстрация

Финальный wheel0.3.0: **43492 байт**, SHA256`11c5da72f3be07ca72a90257a73770c9b97e167d9c2b4f70b2b7831f1865b17c`. Все35 файлов пакета совпадают с src; все35 модулей импортированы из site-packages в чистом venv/foreign cwd без src в sys.path. pip check,CLI help,dgst/derive,демонстрация и полная регрессия PASSED. Проверены корневой AES CLI без новой подкоманды enc,все6 режимов,оба хеша,HMAC verify/подмена,PBKDF2 raw output,иерархия/EtM. [Протокол](verification/sprint8_packaging.json).

Пошаговые команды для преподавателя: [DEMO_GUIDE.md](DEMO_GUIDE.md). Публичный API: [docs/API.md](docs/API.md), пользователь: [docs/USERGUIDE.md](docs/USERGUIDE.md), разработка: [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md). Проект готов к пользовательской проверке diff,публикации и демонстрации в подтверждённой среде. Коммит/push не выполнялись; последний опубликованный С7 остаётся a0f3223baef286e43720199fcb0d00fdf81154ac.

## Реестр всех199 требований

Каждый Must имеет реализацию,проверку,status и evidence в [машинном реестре](verification/sprint8_all_requirements.json); полные исходные подпункты также в [матрице](REQUIREMENTS_MATRIX.md). Таблица ниже составлена из фактически сверенного реестра. Статус не присваивается по одному только наличию кода.

### Спринт 1

| ID | Приоритет | Статус | Реализация / решение | Доказательство |
| :-- | :-- | :-- | :-- | :-- |
| S1-STR-1 | Must | PASSED | Локальный Git и правила исключения | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s1_cli_io.PackagingTests.test_git_packaging_and_readme |
| S1-STR-2 | Must | PASSED | README: назначение, установка/сборка, зависимости, CLI и полный цикл | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s1_cli_io.PackagingTests.test_git_packaging_and_readme |
| S1-STR-3 | Must | PASSED | pyproject.toml; новая сборка и установка wheel | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s1_cli_io.PackagingTests.test_git_packaging_and_readme |
| S1-STR-4 | Should | PASSED | Исходный код **должен** быть организован логично. Рекомендуемая структура: [начало примера структуры] project_root/ ├── src/ # Основной исходный код │ ├── cli_parser.c\\|py │ ├── file_io.c\\|py │ └── modes/ # например, ecb.py или ecb.c ├── include/ # (тольк… | [Реестр исходного спринта](verification/stage1_should_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s1_cli_io.PackagingTests.test_git_packaging_and_readme |
| S1-CLI-1 | Must | PASSED | Установленный cryptocore.exe запускается | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s1_cli_io.CLIIOTests.test_entrypoint_and_roundtrip |
| S1-CLI-2 | Must | PASSED | Полный набор аргументов AES-128 ECB и одна операция | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s1_cli_io.CLIIOTests.test_entrypoint_and_roundtrip |
| S1-CLI-3 | Must | PASSED | Строгий hex-ключ ровно 16 байт | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s1_cli_io.CLIIOTests.test_invalid_values_and_future_features |
| S1-CLI-4 | Must | PASSED | Валидация аргументов, stderr и ненулевые коды | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s1_cli_io.CLIIOTests.test_invalid_values_and_future_features |
| S1-CLI-5 | Could | NOT_VERIFIED | Optional feature/alternative not selected; no claim of completion | [Причина/контракт](SPRINT8_CONTRACTS.md) |
| S1-CRY-1 | Must | PASSED | Только AES-128, блок и ключ 16 байт | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s1_core.AESBlockTests.test_fips197_known_answer |
| S1-CRY-2 | Must | PASSED | Crypto.Cipher.AES как одноблочный примитив; собственных раундов нет | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s1_core.AESBlockTests.test_fips197_known_answer |
| S1-CRY-3 | Must | PASSED | Собственный ECB поверх вызовов одного блока | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s1_core.ECBTests.test_nist_file_prefix_and_decryption |
| S1-CRY-4 | Must | PASSED | Собственный PKCS#7: полное дополнение и строгая проверка | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s1_core.PaddingTests.test_every_padding_length |
| S1-CRY-5 | Must | PASSED | Бинарные потоки, текст UTF-8 и произвольные байты | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s1_cli_io.CLIIOTests.test_entrypoint_and_roundtrip |
| S1-IO-1 | Must | PASSED | Чтение всего входа чанками, память ограничена | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s1_cli_io.CLIIOTests.test_file_chunk_independence |
| S1-IO-2 | Must | PASSED | Запись результата и атомарная публикация | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s1_cli_io.CLIIOTests.test_entrypoint_and_roundtrip |
| S1-IO-3 | Must | PASSED | Ошибки файлов: stderr, код 1, сохранность результата | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s1_cli_io.CLIIOTests.test_file_errors_preserve_existing_output |
| S1-TEST-1 | Must | PASSED | Полный цикл побайтово для пустых/бинарных/граничных файлов | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s1_cli_io.CLIIOTests.test_entrypoint_and_roundtrip |
| S1-TEST-2 | Should | PASSED | Студент **должен** предоставить простой тестовый сценарий или документированный пример в `README.md`, демонстрирующий этот тест полного цикла. | [Реестр исходного спринта](verification/stage1_should_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s1_cli_io.CLIIOTests.test_entrypoint_and_roundtrip |
| S1-TEST-3 | Should | PASSED | Зашифрованный текст, создаваемый инструментом, **следует** сверить с эталонной реализацией (например, с `openssl enc -aes-128-ecb` в командной строке), чтобы убедиться в корректности реализации ECB. | [Реестр исходного спринта](verification/stage1_should_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s1_cli_io.ECBOpenSSLTests.test_ecb_both_directions |

### Спринт 2

| ID | Приоритет | Статус | Реализация / решение | Доказательство |
| :-- | :-- | :-- | :-- | :-- |
| S2-STR-1 | Must | PASSED | Структура, упаковка и регрессия С1 сохранены | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s1_cli_io.PackagingTests.test_git_packaging_and_readme |
| S2-STR-2 | Must | PASSED | README описывает новые режимы, IV и исполняемые сценарии OpenSSL | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s2_io_openssl.IVFileTests.test_all_mode_cli_roundtrips_and_format |
| S2-STR-3 | Must | PASSED | Четыре режима в src/cryptocore/modes | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s2_modes.ModeKATTests.test_cbc_nist |
| S2-CLI-1 | Must | PASSED | CLI принимает cbc/cfb/ofb/ctr | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s2_io_openssl.IVFileTests.test_all_mode_cli_roundtrips_and_format |
| S2-CLI-2 | Must | PASSED | Случайный IV для encrypt; hex-IV только для decrypt | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s2_io_openssl.IVFileTests.test_iv_argument_rules |
| S2-CLI-3 | Should | PASSED | CLI **должен** проверять, что `--iv` указывается только в режиме расшифрования. Если он задан при шифровании, его следует игнорировать с предупреждением либо считать это ошибкой. | [Реестр исходного спринта](verification/stage1_should_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s2_io_openssl.IVFileTests.test_iv_argument_rules |
| S2-CRY-1 | Must | PASSED | AES-128 и библиотечный блок сохранены | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s1_core.AESBlockTests.test_fips197_known_answer |
| S2-CRY-2 | Must | PASSED | Все четыре режима реализованы самостоятельно | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s2_modes.ModeKATTests.test_cbc_nist |
| S2-CRY-3 | Must | PASSED | CBC chaining, CFB-128, OFB feedback, big-endian CTR | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s2_modes.ModeKATTests.test_cbc_nist |
| S2-CRY-4 | Must | PASSED | PKCS#7 только ECB/CBC; потоковые режимы сохраняют длину | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s2_modes.ModeBoundaryTests.test_independent_oracle_and_chunks |
| S2-IV-1 | Must | PASSED | os.urandom(16), отказ при ошибке RNG | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s2_io_openssl.IVFileTests.test_iv_generation_source_and_prefix |
| S2-IV-2 | Must | PASSED | IV16 записывается префиксом перед C | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s2_io_openssl.IVFileTests.test_iv_generation_source_and_prefix |
| S2-IV-3 | Must | PASSED | Чтение IV-префикса либо весь вход как raw C при --iv | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s2_io_openssl.IVFileTests.test_all_mode_cli_roundtrips_and_format |
| S2-IV-4 | Must | PASSED | Ровно 16 байт для четырёх IV-режимов; ECB без IV | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s2_modes.ModeBoundaryTests.test_invalid_iv_and_mode |
| S2-IO-1 | Must | PASSED | Префикс записывается раньше шифртекста | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s2_io_openssl.IVFileTests.test_iv_generation_source_and_prefix |
| S2-IO-2 | Must | PASSED | Без --iv первые 16 байт снимаются с того же input handle | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s2_io_openssl.IVFileTests.test_all_mode_cli_roundtrips_and_format |
| S2-IO-3 | Must | PASSED | Усечённый IV отклоняется без порчи output | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s2_io_openssl.IVFileTests.test_short_iv_and_cbc_corruption_preserve_output |
| S2-TEST-1 | Must | PASSED | Полный цикл для всех новых режимов | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s2_io_openssl.IVFileTests.test_all_mode_cli_roundtrips_and_format |
| S2-TEST-2 | Must | PASSED | CryptoCore -> OpenSSL для всех четырёх режимов | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s2_io_openssl.ModesOpenSSLTests.test_cbc_both_directions |
| S2-TEST-3 | Must | PASSED | OpenSSL -> CryptoCore для всех четырёх режимов | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s2_io_openssl.ModesOpenSSLTests.test_cbc_both_directions |
| S2-TEST-4 | Should | PASSED | Студент **должен** привести в `README.md` тестовый сценарий или подробные команды, демонстрирующие успешные тесты совместимости для каждого из четырёх новых режимов. | [Реестр исходного спринта](verification/stage1_should_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s2_io_openssl.ModesOpenSSLTests.test_cbc_both_directions |

### Спринт 3

| ID | Приоритет | Статус | Реализация / решение | Доказательство |
| :-- | :-- | :-- | :-- | :-- |
| S3-STR-1 | Must | PASSED | Упаковка/структура С1-С2 сохранены; прежние тесты прошли | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s1_cli_io.PackagingTests.test_git_packaging_and_readme |
| S3-STR-2 | Must | PASSED | Выделенный модуль cryptocore.csprng | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s3_csprng.CSPRNGTests.test_signature_and_lengths |
| S3-STR-3 | Must | PASSED | README и TESTING: автоматический ключ, свойства RNG, процедура STS | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s3_keys.GeneratedKeyTests.test_generated_key_roundtrip_all_modes |
| S3-CLI-1 | Must | PASSED | Отсутствие --key разрешено при шифровании | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s3_keys.GeneratedKeyTests.test_generated_key_roundtrip_all_modes |
| S3-CLI-2 | Must | PASSED | Явный ключ используется без изменения | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s3_keys.GeneratedKeyTests.test_supplied_key_unchanged_and_weak_warning |
| S3-CLI-3 | Must | PASSED | Новый ключ 16 байт, hex stdout и продолжение шифрования | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s3_keys.GeneratedKeyTests.test_generated_key_roundtrip_all_modes |
| S3-CLI-4 | Must | PASSED | --key обязателен при расшифровании всех режимов | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s3_keys.GeneratedKeyTests.test_decryption_requires_key_all_modes |
| S3-CLI-5 | Should | PASSED | Если ключ, предоставленный пользователем, выглядит слабым (например, все нули или последовательные байты), инструменту **следует** вывести предупреждение в `stderr`. Это требование уровня "Should" для поощрения лучших практик. | [Реестр исходного спринта](verification/stage1_should_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s3_keys.GeneratedKeyTests.test_supplied_key_unchanged_and_weak_warning |
| S3-RNG-1 | Must | PASSED | Выделенная функция генерации байтов | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s3_csprng.CSPRNGTests.test_signature_and_lengths |
| S3-RNG-2 | Must | PASSED | generate_random_bytes(num_bytes: int) -> bytes | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s3_csprng.CSPRNGTests.test_signature_and_lengths |
| S3-RNG-3 | Must | PASSED | Источником является os.urandom | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s3_csprng.CSPRNGTests.test_uses_os_urandom |
| S3-RNG-4 | Must | PASSED | Некриптографического RNG и fallback нет; обзор csprng.py | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s3_csprng.CSPRNGTests.test_uses_os_urandom |
| S3-RNG-5 | Must | PASSED | Единый модуль генерирует ключ и все IV | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s3_keys.GeneratedKeyTests.test_key_printed_immediately_once_and_never_serialized |
| S3-RNG-6 | Must | PASSED | Ошибки OS/неверный результат RNG дают понятное исключение/CLI-отказ | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s3_csprng.CSPRNGTests.test_os_failures_and_malformed_results |
| S3-KEY-1 | Must | PASSED | Автоматический AES-128 ключ имеет длину 16 байт | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s3_keys.GeneratedKeyTests.test_generated_key_roundtrip_all_modes |
| S3-KEY-2 | Must | PASSED | Вывод ключа сразу после генерации, ровно один раз | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s3_keys.GeneratedKeyTests.test_key_printed_immediately_once_and_never_serialized |
| S3-KEY-3 | Must | PASSED | Формат только IV\|\|C либо C, поля ключа нет | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s3_keys.GeneratedKeyTests.test_key_printed_immediately_once_and_never_serialized |
| S3-IV-1 | Must | PASSED | Все четыре IV-режима используют generate_random_bytes | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s2_io_openssl.IVFileTests.test_iv_generation_source_and_prefix |
| S3-IV-2 | Must | PASSED | Форматы и обработка IV С2 не изменены | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s2_io_openssl.IVFileTests.test_all_mode_cli_roundtrips_and_format |
| S3-TEST-1 | Must | PASSED | Полный цикл со сгенерированным ключом для всех режимов | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s3_keys.GeneratedKeyTests.test_generated_key_roundtrip_all_modes |
| S3-TEST-2 | Must | PASSED | Ровно 1000 ключей по 16 байт, повторов нет | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s3_csprng.CSPRNGTests.test_1000_unique_keys |
| S3-TEST-3 | Must | PASSED | Официальный NIST STS 2.1.2: 15/15 семейств и 188/188 подтестов; 800 потоков, корректный учёт применимости. | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s3_keys.NISTSTSAvailabilityTests.test_official_nist_sts_all_15 |
| S3-TEST-4 | Should | PASSED | **Базовый тест распределения:** тестовому сценарию **следует** выполнять простую проверку энтропии, например убеждаться, что у сгенерированных ключей средний вес Хэмминга высокий (около 50% битов равны `1`). | [Реестр исходного спринта](verification/stage1_should_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s3_csprng.CSPRNGTests.test_basic_hamming_distribution |
| S3-TEST-5 | Must | PASSED | Оба направления совместимости С2 сохранены | [Реестр исходного спринта](verification/stage1_requirements_recheck.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s2_io_openssl.ModesOpenSSLTests.test_cbc_both_directions |

### Спринт 4

| ID | Приоритет | Статус | Реализация / решение | Доказательство |
| :-- | :-- | :-- | :-- | :-- |
| S4-STR-1 | Must | PASSED | Inherited Git, README, packaging, structure and prior sprint functionality | [Реестр исходного спринта](verification/sprint4_requirements.json), [финальный прогон](verification/sprint8_tests_final.json) |
| S4-STR-2 | Must | PASSED | src/cryptocore/hash; own SHA256/SHA3_256 and generated Python rounds | [Реестр исходного спринта](verification/sprint4_requirements.json), [финальный прогон](verification/sprint8_tests_final.json) |
| S4-STR-3 | Must | PASSED | README documents dgst, files, both algorithms and security properties | [Реестр исходного спринта](verification/sprint4_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s1_cli_io.PackagingTests.test_git_packaging_and_readme |
| S4-STR-4 | Must | PASSED | Setuptools includes all new modules; actual isolated wheel installation | [Реестр исходного спринта](verification/sprint4_requirements.json), [финальный прогон](verification/sprint8_tests_final.json) |
| S4-CLI-1 | Must | PASSED | Installed console entry point dispatches dgst | [Реестр исходного спринта](verification/sprint4_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s4_dgst.DigestCLITests.test_actual_cli_stdout_output_binary_and_empty |
| S4-CLI-2 | Must | PASSED | sha256/sha3-256, required input, explicit output and stdin | [Реестр исходного спринта](verification/sprint4_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s4_dgst.DigestCLITests.test_invalid_cli_and_forbidden_encryption_flags |
| S4-CLI-3 | Must | PASSED | Ordinary dgst rejects key/mode/iv/encrypt/decrypt | [Реестр исходного спринта](verification/sprint4_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s4_dgst.DigestCLITests.test_invalid_cli_and_forbidden_encryption_flags |
| S4-CLI-4 | Must | PASSED | Lowercase digest, two spaces, original path, LF | [Реестр исходного спринта](verification/sprint4_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s4_dgst.DigestCLITests.test_actual_cli_stdout_output_binary_and_empty |
| S4-CLI-5 | Should | PASSED | Atomic UTF8/LF digest records via --output, no stdout on success; filesystem failures preserve files | [Реестр исходного спринта](verification/sprint4_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s4_dgst.DigestCLITests.test_actual_cli_stdout_output_binary_and_empty |
| S4-HASH-1 | Must | PASSED | Own FIPS 180-4, IV/K, message schedule, 64 rounds, 64-bit length and padding | [Реестр исходного спринта](verification/sprint4_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s4_sha256.SHA256Tests.test_nist_all_short_and_long_messages |
| S4-HASH-2 | Must | PASSED | Own FIPS 202, 1600-bit sponge, rate 1088/capacity 512, 24 rounds and SHA3 suffix | [Реестр исходного спринта](verification/sprint4_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s4_sha3.SHA3Tests.test_nist_all_short_and_long_messages |
| S4-HASH-3 | Could | NOT_VERIFIED | Optional feature/alternative not selected; no claim of completion | [Причина/контракт](SPRINT8_CONTRACTS.md) |
| S4-HASH-4 | Must | PASSED | Empty inputs through complete files of 1000000001 bytes | [Реестр исходного спринта](verification/sprint4_requirements.json), [финальный прогон](verification/sprint8_tests_final.json) |
| S4-HASH-5 | Must | PASSED | Bounded state/tail and file reads; measured full-run working set | [Реестр исходного спринта](verification/sprint4_requirements.json), [финальный прогон](verification/sprint8_tests_final.json) |
| S4-HASH-6 | Must | PASSED | Exactly 64 lowercase hex digits | [Реестр исходного спринта](verification/sprint4_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s4_sha256.SHA256Tests.test_types_length_limit_and_bounded_tail |
| S4-IO-1 | Must | PASSED | Binary file/stdin reads | [Реестр исходного спринта](verification/sprint4_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s4_dgst.DigestCLITests.test_actual_cli_stdout_output_binary_and_empty |
| S4-IO-2 | Must | PASSED | 65536-byte reads under a proven 96 MiB per-process limit | [Реестр исходного спринта](verification/sprint4_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s4_dgst.DigestCLITests.test_stream_reads_are_bounded_and_partial_read_error |
| S4-IO-3 | Must | PASSED | Identical output-file and stdout bytes | [Реестр исходного спринта](verification/sprint4_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s4_dgst.DigestCLITests.test_actual_cli_stdout_output_binary_and_empty |
| S4-IO-4 | Must | PASSED | Filesystem/partial-write/replace errors, Windows locks, alias protection and output preservation | [Реестр исходного спринта](verification/sprint4_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s4_dgst.DigestCLITests.test_read_errors_preserve_output_and_do_not_publish_digest |
| S4-TEST-1 | Must | PASSED | All selected original NIST byte-oriented ShortMsg/LongMsg/Monte Carlo response files | [Реестр исходного спринта](verification/sprint4_requirements.json), [финальный прогон](verification/sprint8_tests_final.json) |
| S4-TEST-2 | Must | PASSED | Empty SHA-256/SHA3-256 inputs through API and CLI | [Реестр исходного спринта](verification/sprint4_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s4_dgst.DigestCLITests.test_actual_cli_stdout_output_binary_and_empty |
| S4-TEST-3 | Must | PASSED | Real sha256sum and original sha3sum, native binary/text output adaptation | [Реестр исходного спринта](verification/sprint4_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s4_dgst.HashSystemCompatibilityTests.test_real_sha256sum |
| S4-TEST-4 | Must | PASSED | Sequential full SHA3-256 then SHA-256 on the shared minimum >1 GB file | [Реестр исходного спринта](verification/sprint4_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s4_evidence.HashEvidenceTests.test_completed_large_hash_runs |
| S4-TEST-5 | Should | PASSED | One-bit input change for SHA256 and SHA3-256; distances measured against independently confirmed digests | [Реестр исходного спринта](verification/sprint4_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s4_evidence.HashEvidenceTests.test_one_bit_avalanche |
| S4-TEST-6 | Could | PASSED | Actual own SHA256/SHA3-256 vs sha256sum/original sha3sum at 4096, 65536 and 1048576 bytes; no algorithm changes | [Реестр исходного спринта](verification/sprint8_benchmark_final.json), [финальный прогон](verification/sprint8_tests_final.json) |

### Спринт 5

| ID | Приоритет | Статус | Реализация / решение | Доказательство |
| :-- | :-- | :-- | :-- | :-- |
| S5-STR-1 | Must | PASSED | Prior 85 test IDs all passed again; isolated wheel retains prior APIs/CLI | [Реестр исходного спринта](verification/sprint5_requirements.json), [финальный прогон](verification/sprint8_tests_final.json) |
| S5-STR-2 | Must | PASSED | cryptocore.mac.HMAC plus bounded MAC record IO in installed package | [Реестр исходного спринта](verification/sprint5_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s5_hmac.HMACTests.test_own_sha256_and_no_library_mac_computation |
| S5-STR-3 | Must | PASSED | README describes generation, verification, secret keys and HMAC security | [Реестр исходного спринта](verification/sprint5_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s5_hmac_cli.HMACCLITests.test_rfc_file_stdout_and_output_format |
| S5-CLI-1 | Must | PASSED | dgst --hmac dispatches own HMAC-SHA256 | [Реестр исходного спринта](verification/sprint5_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s5_hmac_cli.HMACCLITests.test_rfc_file_stdout_and_output_format |
| S5-CLI-2 | Must | PASSED | Required explicit even-length hex key, variable length; no key in ordinary dgst | [Реестр исходного спринта](verification/sprint5_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s5_hmac_cli.HMACCLITests.test_key_lengths_empty_file_and_implicit_sha256 |
| S5-CLI-3 | Must | PASSED | 64 lowercase hex digits, one space, input path, UTF-8/LF | [Реестр исходного спринта](verification/sprint5_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s5_hmac_cli.HMACCLITests.test_rfc_file_stdout_and_output_format |
| S5-CLI-4 | Should | PASSED | --verify is implemented because IO-2/TEST-2..4 require it (C10) | [Реестр исходного спринта](verification/sprint5_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s5_hmac_cli.HMACCLITests.test_generate_then_verify_and_flexible_record |
| S5-CLI-5 | Could | NOT_VERIFIED | Optional feature/alternative not selected; no claim of completion | [Причина/контракт](SPRINT8_CONTRACTS.md) |
| S5-MAC-1 | Must | PASSED | RFC 2104 construction calls own SHA256; library only compares tags | [Реестр исходного спринта](verification/sprint5_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s5_hmac.HMACTests.test_own_sha256_and_no_library_mac_computation |
| S5-MAC-2 | Must | PASSED | Hash keys longer than 64 bytes; zero pad short keys | [Реестр исходного спринта](verification/sprint5_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s5_hmac.HMACTests.test_key_normalization_and_zero_padding |
| S5-MAC-3 | Must | PASSED | Inner/outer hashes with 0x36/0x5c pads, snapshot digest | [Реестр исходного спринта](verification/sprint5_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s5_hmac.HMACTests.test_rfc4231_all_seven_cases |
| S5-MAC-4 | Must | PASSED | Variable bytes key including empty, 16/64/100/131/1024 bytes | [Реестр исходного спринта](verification/sprint5_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s5_hmac.HMACTests.test_key_and_message_boundaries_against_independent_hmac |
| S5-MAC-5 | Must | PASSED | Bounded state and 65536-byte file reads | [Реестр исходного спринта](verification/sprint5_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s5_evidence.HMACMemoryEvidenceTests.test_completed_file_larger_than_available_process_memory |
| S5-MAC-6 | Could | NOT_VERIFIED | Optional feature/alternative not selected; no claim of completion | [Причина/контракт](SPRINT8_CONTRACTS.md) |
| S5-IO-1 | Must | PASSED | Binary file/stdin chunks using shared digest_input | [Реестр исходного спринта](verification/sprint5_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s5_hmac_cli.HMACCLITests.test_stdin_and_multiple_real_file_chunks |
| S5-IO-2 | Must | PASSED | Bounded UTF-8/BOM expected-record parsing; full hex tag, filename ignored | [Реестр исходного спринта](verification/sprint5_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s5_hmac_cli.HMACCLITests.test_generate_then_verify_and_flexible_record |
| S5-IO-3 | Must | PASSED | Atomic HMAC record publication; preserve source/output on errors | [Реестр исходного спринта](verification/sprint5_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s5_hmac_cli.HMACCLITests.test_rfc_file_stdout_and_output_format |
| S5-TEST-1 | Must | PASSED | RFC 4231 cases 1-7 from official hex fields; case 5 is explicitly a prefix check | [Реестр исходного спринта](verification/sprint5_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s5_hmac.HMACTests.test_rfc4231_all_seven_cases |
| S5-TEST-2 | Must | PASSED | Generate then verify same MAC, exit 0 and explicit success | [Реестр исходного спринта](verification/sprint5_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s5_hmac_cli.HMACCLITests.test_generate_then_verify_and_flexible_record |
| S5-TEST-3 | Must | PASSED | A one-bit input change fails verification, exit 1 | [Реестр исходного спринта](verification/sprint5_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s5_hmac_cli.HMACCLITests.test_one_bit_file_tamper_is_rejected |
| S5-TEST-4 | Must | PASSED | Wrong key and corrupted full tag fail; binary compare_digest is exercised | [Реестр исходного спринта](verification/sprint5_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s5_hmac_cli.HMACCLITests.test_wrong_key_and_corrupted_tag_are_rejected |
| S5-TEST-5 | Must | PASSED | 16/64/100 byte keys plus boundary keys independently verified | [Реестр исходного спринта](verification/sprint5_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s5_hmac.HMACTests.test_key_and_message_boundaries_against_independent_hmac |
| S5-TEST-6 | Must | PASSED | Empty message/file, including empty-key API | [Реестр исходного спринта](verification/sprint5_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s5_hmac.HMACTests.test_key_and_message_boundaries_against_independent_hmac |
| S5-TEST-7 | Must | PASSED | Actual complete 100663297-byte HMAC under enforced 64 MiB process limit | [Реестр исходного спринта](verification/sprint5_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s5_evidence.HMACMemoryEvidenceTests.test_completed_file_larger_than_available_process_memory |
| S5-TEST-8 | Could | NOT_VERIFIED | Optional feature/alternative not selected; no claim of completion | [Причина/контракт](SPRINT8_CONTRACTS.md) |

### Спринт 6

| ID | Приоритет | Статус | Реализация / решение | Доказательство |
| :-- | :-- | :-- | :-- | :-- |
| S6-STR-1 | Must | PASSED | Previous 104 tests passed; original requirements, evidence and crypto core hashes retained | [Реестр исходного спринта](verification/sprint6_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s6_evidence.Sprint6EvidenceTests.test_previous_evidence_requirements_and_core_preserved |
| S6-STR-2 | Must | PASSED | Own GCM plus aead/EtM and file workflow included in installed wheel | [Реестр исходного спринта](verification/sprint6_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s6_evidence.Sprint6EvidenceTests.test_official_fixture_integrity_and_own_runtime |
| S6-STR-3 | Must | PASSED | README and dedicated GCM/EtM contracts, examples, failure/security documentation | [Реестр исходного спринта](verification/sprint6_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s6_cli_io.GCMFileTests.test_cli_roundtrip_explicit_nonce_and_openssl_both_directions |
| S6-STR-4 | Must | PASSED | Fresh offline wheel installation; all runtime Python files match archive | [Реестр исходного спринта](verification/sprint6_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s6_evidence.Sprint6EvidenceTests.test_official_fixture_integrity_and_own_runtime |
| S6-CLI-1 | Must | PASSED | --mode gcm on actual installed console entry point | [Реестр исходного спринта](verification/sprint6_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s6_cli_io.GCMFileTests.test_cli_roundtrip_explicit_nonce_and_openssl_both_directions |
| S6-CLI-2 | Must | PASSED | Strict optional hex --aad, empty default; rejected on other modes | [Реестр исходного спринта](verification/sprint6_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s6_cli_io.GCMFileTests.test_invalid_arguments_and_no_new_commands |
| S6-CLI-3 | Must | PASSED | Random CSPRNG nonce12 prefix; no explicit encrypt IV | [Реестр исходного спринта](verification/sprint6_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s6_cli_io.GCMFileTests.test_1000_random_nonce_prefixes_and_generated_key |
| S6-CLI-4 | Must | PASSED | C05 explicit: prefix12 without --iv, raw C/tag with --iv; no heuristics | [Реестр исходного спринта](verification/sprint6_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s6_cli_io.GCMFileTests.test_cli_roundtrip_explicit_nonce_and_openssl_both_directions |
| S6-CLI-5 | Must | PASSED | Authentication failure returns 1, no stdout/plaintext, preserves output | [Реестр исходного спринта](verification/sprint6_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s6_cli_io.GCMFileTests.test_authentication_failures_preserve_output_and_hide_plaintext |
| S6-AEAD-1 | Must | PASSED | Own HMAC EtM with separate Ke16/Km32 and full tag32; explicitly requested C18 canonical extension, NOT literal MAC(C\|\|AAD) | [Реестр исходного спринта](verification/sprint6_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s6_etm.EtMTests.test_all_modes_empty_and_boundary_messages |
| S6-AEAD-2 | Must | PASSED | Own GCM SP800-38D with single-block AES only | [Реестр исходного спринта](verification/sprint6_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s6_gcm.GCMTests.test_official_nist_full_tag_vectors |
| S6-AEAD-3 | Must | PASSED | GF polynomial/table multiplier verified against Algorithm1; actual performance benchmark | [Реестр исходного спринта](verification/sprint6_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s6_gcm.GCMTests.test_field_tables_and_inc32 |
| S6-AEAD-4 | Must | PASSED | Variable nonces/J0, arbitrary allowed AAD/message byte lengths; streaming/limits | [Реестр исходного спринта](verification/sprint6_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s6_gcm.GCMTests.test_stream_partitions_against_independent_implementations |
| S6-AEAD-5 | Must | PASSED | Full tag16, nonce12/C/tag16 file; no PKCS7 | [Реестр исходного спринта](verification/sprint6_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s6_cli_io.GCMFileTests.test_cli_roundtrip_explicit_nonce_and_openssl_both_directions |
| S6-AEAD-6 | Must | PASSED | No plaintext before tag; same private ciphertext snapshot decrypted | [Реестр исходного спринта](verification/sprint6_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s6_gcm.GCMTests.test_no_plaintext_before_verify_and_cleanup |
| S6-IO-1 | Must | PASSED | Binary nonce12/C/tag16 writer | [Реестр исходного спринта](verification/sprint6_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s6_cli_io.GCMFileTests.test_cli_roundtrip_explicit_nonce_and_openssl_both_directions |
| S6-IO-2 | Must | PASSED | Binary parser with explicit C05 raw variant and truncated input rejection | [Реестр исходного спринта](verification/sprint6_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s6_cli_io.GCMFileTests.test_cli_roundtrip_explicit_nonce_and_openssl_both_directions |
| S6-IO-3 | Must | PASSED | No output created before authentication; cleanup/preserve on all tested IO failures | [Реестр исходного спринта](verification/sprint6_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s6_cli_io.GCMFileTests.test_no_output_temporary_before_tag_and_input_mutation_snapshot |
| S6-IO-4 | Must | PASSED | Bytes/chunk AAD API; CLI hex decoded strictly to bytes | [Реестр исходного спринта](verification/sprint6_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s6_gcm.GCMTests.test_stream_partitions_against_independent_implementations |
| S6-TEST-1 | Must | PASSED | All 2250 official AES128/full-tag CAVP records | [Реестр исходного спринта](verification/sprint6_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s6_gcm.GCMTests.test_official_nist_full_tag_vectors |
| S6-TEST-2 | Must | PASSED | API and actual CLI roundtrips, empty/boundary/multichunk data | [Реестр исходного спринта](verification/sprint6_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s6_gcm.GCMTests.test_stream_partitions_against_independent_implementations |
| S6-TEST-3 | Must | PASSED | Wrong but valid hex AAD fails authentication with no plaintext | [Реестр исходного спринта](verification/sprint6_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s6_cli_io.GCMFileTests.test_authentication_failures_preserve_output_and_hide_plaintext |
| S6-TEST-4 | Must | PASSED | Every bit of sample nonce/C/AAD/tag/key tested; CLI failures preserve files | [Реестр исходного спринта](verification/sprint6_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s6_gcm.GCMTests.test_every_bit_tampering_and_wrong_key |
| S6-TEST-5 | Must | PASSED | 1000 actual encrypt workflows produce 1000 unique nonce12; empirical only | [Реестр исходного спринта](verification/sprint6_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s6_cli_io.GCMFileTests.test_1000_random_nonce_prefixes_and_generated_key |
| S6-TEST-6 | Must | PASSED | Empty AAD and empty plaintext checked against official/independent references | [Реестр исходного спринта](verification/sprint6_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s6_gcm.GCMTests.test_official_nist_full_tag_vectors |
| S6-TEST-7 | Must | PASSED | Real 100663297-byte AAD in both phases under enforced 67108864-byte process limit; OpenSSL EVP tag equality | [Реестр исходного спринта](verification/sprint6_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s6_evidence.Sprint6EvidenceTests.test_completed_real_aad_larger_than_process_memory |
| S6-TEST-8 | Should | PASSED | Real independent OpenSSL EVP AES128-GCM in both directions via test-only ctypes C ABI | [Реестр исходного спринта](verification/sprint6_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s6_gcm.GCMTests.test_stream_partitions_against_independent_implementations |
| S6-TEST-9 | Must | PASSED | EtM all five existing modes, independent canonical HMAC oracle, tampering/truncation/no decrypt before MAC | [Реестр исходного спринта](verification/sprint6_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s6_etm.EtMTests.test_all_modes_empty_and_boundary_messages |

### Спринт 7

| ID | Приоритет | Статус | Реализация / решение | Доказательство |
| :-- | :-- | :-- | :-- | :-- |
| S7-STR-1 | Must | PASSED | Previous 126 tests retained; protected algorithms, requirements and evidence preserved | [Реестр исходного спринта](verification/sprint7_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s7_evidence.Sprint7EvidenceTests.test_all_previous_126_test_ids_remain |
| S7-STR-2 | Must | PASSED | Existing cryptocore namespace, kdf/pbkdf2.py and hierarchy.py | [Реестр исходного спринта](verification/sprint7_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s7_evidence.Sprint7EvidenceTests.test_fixture_provenance_and_own_runtime_dependencies |
| S7-STR-3 | Must | PASSED | README and KDF.md: CLI, stretching, salt, iterations, hierarchy and security | [Реестр исходного спринта](verification/sprint7_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s7_derive.DeriveCLITests.test_unicode_special_password_and_strict_uppercase_salt |
| S7-STR-4 | Must | PASSED | Wheel includes all source modules byte-for-byte, isolated installation | [Реестр исходного спринта](verification/sprint7_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s7_kdf.HierarchyTests.test_reference_multiblock_counter_and_lengths |
| S7-CLI-1 | Must | PASSED | Installed derive entry point | [Реестр исходного спринта](verification/sprint7_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s7_derive.DeriveCLITests.test_binary_output_only_key_and_stdout_retained |
| S7-CLI-2 | Must | PASSED | All specified options; pbkdf2/100000/32 defaults, strict salt, generated salt | [Реестр исходного спринта](verification/sprint7_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s7_derive.DeriveCLITests.test_defaults_execute_100000_iterations_and_32_bytes |
| S7-CLI-3 | Must | PASSED | Lowercase KEY_HEX, two spaces, SALT_HEX, LF even with output | [Реестр исходного спринта](verification/sprint7_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s7_derive.DeriveCLITests.test_binary_output_only_key_and_stdout_retained |
| S7-CLI-4 | Should | PASSED | Optional output publishes exact binary DK | [Реестр исходного спринта](verification/sprint7_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s7_derive.DeriveCLITests.test_binary_output_only_key_and_stdout_retained |
| S7-CLI-5 | Could | NOT_VERIFIED | Optional feature/alternative not selected; no claim of completion | [Причина/контракт](SPRINT8_CONTRACTS.md) |
| S7-KDF-1 | Must | PASSED | Own PBKDF2 with own HMAC/SHA256; actual 1M, no arbitrary time SLA | [Реестр исходного спринта](verification/sprint7_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s7_evidence.Sprint7EvidenceTests.test_fixture_provenance_and_own_runtime_dependencies |
| S7-KDF-2 | Must | PASSED | INT32_BE counters, every U iteration, XOR, multi-block concatenation and truncation | [Реестр исходного спринта](verification/sprint7_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s7_kdf.PBKDF2Tests.test_all_lengths_1_through_100_and_block_boundaries |
| S7-KDF-3 | Must | PASSED | Bytes inputs: empty/binary/short/long passwords and salts | [Реестр исходного спринта](verification/sprint7_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s7_kdf.PBKDF2Tests.test_empty_binary_short_long_passwords_and_salts |
| S7-KDF-4 | Must | PASSED | Exact dkLen, 1..100 sweep and boundary/overflow validation | [Реестр исходного спринта](verification/sprint7_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s7_kdf.PBKDF2Tests.test_all_lengths_1_through_100_and_block_boundaries |
| S7-KDF-5 | Must | PASSED | Course HMAC context/counter hierarchy, UTF8, nonempty purposes, counter bounds | [Реестр исходного спринта](verification/sprint7_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s7_kdf.HierarchyTests.test_reference_multiblock_counter_and_lengths |
| S7-IO-1 | Must | PASSED | Password argument, UTF8 without normalization, diagnostics omit values | [Реестр исходного спринта](verification/sprint7_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s7_derive.DeriveCLITests.test_unicode_special_password_and_strict_uppercase_salt |
| S7-IO-2 | Must | PASSED | Strict hex or existing CSPRNG 16-byte salt; explicit empty differs from omission | [Реестр исходного спринта](verification/sprint7_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s7_derive.DeriveCLITests.test_empty_password_and_explicit_empty_salt |
| S7-IO-3 | Must | PASSED | Raw key only, no salt/header; failure preserves output | [Реестр исходного спринта](verification/sprint7_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s7_derive.DeriveCLITests.test_binary_output_only_key_and_stdout_retained |
| S7-IO-4 | Should | PASSED | Best-effort local-reference release and mutable-buffer wipe; Python limits documented | [Реестр исходного спринта](verification/sprint7_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s7_kdf.PBKDF2Tests.test_mutable_work_buffer_wiped_on_success_and_failure |
| S7-TEST-1 | Must | PASSED | Both complete RFC7914 section11 SHA256 vectors under approved C19, not RFC6070 SHA1 | [Реестр исходного спринта](verification/sprint7_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s7_kdf.PBKDF2Tests.test_rfc7914_both_complete_vectors |
| S7-TEST-2 | Must | PASSED | Repeated equal inputs produce identical bytes and match independent oracle | [Реестр исходного спринта](verification/sprint7_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s7_kdf.PBKDF2Tests.test_determinism_and_full_iteration_xor |
| S7-TEST-3 | Must | PASSED | Every requested length from 1 through 100 independently checked | [Реестр исходного спринта](verification/sprint7_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s7_kdf.PBKDF2Tests.test_all_lengths_1_through_100_and_block_boundaries |
| S7-TEST-4 | Must | PASSED | Actual installed OpenSSL kdf SHA256, explicit hex inputs, byte comparison | [Реестр исходного спринта](verification/sprint7_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s7_openssl.OpenSSLKDFTests.test_real_openssl_binary_pbkdf2_sha256 |
| S7-TEST-5 | Must | PASSED | Deterministic hierarchy and independent HMAC references | [Реестр исходного спринта](verification/sprint7_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s7_kdf.HierarchyTests.test_reference_multiblock_counter_and_lengths |
| S7-TEST-6 | Must | PASSED | Distinct fixed purpose/Unicode contexts; same-context prefix property explicit | [Реестр исходного спринта](verification/sprint7_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.unit.test_s7_kdf.HierarchyTests.test_context_separation_and_same_context_prefix_property |
| S7-TEST-7 | Must | PASSED | 1000 real random 16-byte salts with no duplicates plus actual derive integration | [Реестр исходного спринта](verification/sprint7_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s7_derive.DeriveCLITests.test_real_1000_random_salts_and_automatic_cli_integration |
| S7-TEST-8 | Should | PASSED | Actual measured 10k/100k/1M, dkLen32, time/peak RAM/platform and independent comparison | [Реестр исходного спринта](verification/sprint7_requirements.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s7_evidence.Sprint7EvidenceTests.test_real_10k_100k_1m_measurements_match_current_kdf |

### Спринт 8

| ID | Приоритет | Статус | Реализация / решение | Доказательство |
| :-- | :-- | :-- | :-- | :-- |
| S8-STR-1 | Must | PASSED | Preserve APIs, formats and all 151 prior test IDs | [Проверка С8](verification/sprint8_preservation.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s8_documentation.FinalDocumentationTests.test_api_fenced_python_examples_actually_execute |
| S8-STR-2 | Must | PASSED | Create docs/API.md, USERGUIDE.md and DEVELOPMENT.md | [Проверка С8](verification/sprint8_preservation.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s8_documentation.FinalDocumentationTests.test_api_fenced_python_examples_actually_execute |
| S8-STR-3 | Must | PASSED | Retain tests/unit, integration, vectors and runner | [Проверка С8](verification/sprint8_preservation.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s8_documentation.FinalDocumentationTests.test_api_fenced_python_examples_actually_execute |
| S8-STR-4 | Must | PASSED | Consistent runtime module docstrings and documented contracts | [Проверка С8](verification/sprint8_preservation.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s8_documentation.FinalDocumentationTests.test_api_fenced_python_examples_actually_execute |
| S8-TEST-1 | Must | PASSED | Public API tests and approved C25 coverage metric | [Проверка С8](verification/sprint8_coverage_final.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s8_documentation.FinalDocumentationTests.test_api_fenced_python_examples_actually_execute |
| S8-TEST-2 | Must | PASSED | Full authoritative KAT suite, RFC7914 per approved C19 | [Проверка С8](verification/sprint8_tests_final.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s8_documentation.FinalDocumentationTests.test_api_fenced_python_examples_actually_execute |
| S8-TEST-3 | Must | PASSED | Cross-component CLI and library workflows | [Проверка С8](verification/sprint8_tests_final.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s8_documentation.FinalDocumentationTests.test_api_fenced_python_examples_actually_execute |
| S8-TEST-4 | Must | PASSED | Malformed inputs, authentication and filesystem fault tests | [Проверка С8](verification/sprint8_tests_final.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s8_documentation.FinalDocumentationTests.test_api_fenced_python_examples_actually_execute |
| S8-TEST-5 | Should | PASSED | Comparable AES/hash benchmarks and retained measured PBKDF2 | [Проверка С8](verification/sprint8_benchmark_final.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s8_documentation.FinalDocumentationTests.test_api_fenced_python_examples_actually_execute |
| S8-TEST-6 | Must | PASSED | Real external compatibility checks | [Проверка С8](verification/sprint8_tests_final.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s8_documentation.FinalDocumentationTests.test_api_fenced_python_examples_actually_execute |
| S8-TEST-7 | Should | PASSED | Validate historical >1GB runs and available secret-buffer cleanup | [Проверка С8](verification/sprint8_security_audit.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s8_documentation.FinalDocumentationTests.test_api_fenced_python_examples_actually_execute |
| S8-TEST-8 | Must | PASSED | One-command execution of full test suite | [Проверка С8](verification/sprint8_tests_final.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s8_documentation.FinalDocumentationTests.test_api_fenced_python_examples_actually_execute |
| S8-DOC-1 | Must | PASSED | Document every actual public module/class/function | [Проверка С8](verification/sprint8_documentation.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s8_documentation.FinalDocumentationTests.test_api_fenced_python_examples_actually_execute |
| S8-DOC-2 | Must | PASSED | Typed signatures, units/limits, results/errors, examples/security | [Проверка С8](verification/sprint8_documentation.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s8_documentation.FinalDocumentationTests.test_api_fenced_python_examples_actually_execute |
| S8-DOC-3 | Must | PASSED | Module-organized API, explicitly absent optional CMAC | [Проверка С8](verification/sprint8_documentation.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s8_documentation.FinalDocumentationTests.test_api_fenced_python_examples_actually_execute |
| S8-DOC-4 | Should | PASSED | Dependency diagram | [Проверка С8](verification/sprint8_documentation.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s8_documentation.FinalDocumentationTests.test_api_fenced_python_examples_actually_execute |
| S8-DOC-5 | Must | PASSED | Version and compatibility notes | [Проверка С8](verification/sprint8_documentation.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s8_documentation.FinalDocumentationTests.test_api_fenced_python_examples_actually_execute |
| S8-UG-1 | Must | PASSED | Full current CLI guide | [Проверка С8](verification/sprint8_documentation.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s8_documentation.FinalDocumentationTests.test_api_fenced_python_examples_actually_execute |
| S8-UG-2 | Must | PASSED | Platform-specific installation instructions | [Проверка С8](verification/sprint8_documentation.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s8_documentation.FinalDocumentationTests.test_api_fenced_python_examples_actually_execute |
| S8-UG-3 | Must | PASSED | All main scenarios and tamper demonstration | [Проверка С8](verification/sprint8_documentation.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s8_documentation.FinalDocumentationTests.test_api_fenced_python_examples_actually_execute |
| S8-UG-4 | Must | PASSED | Troubleshooting | [Проверка С8](verification/sprint8_documentation.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s8_documentation.FinalDocumentationTests.test_api_fenced_python_examples_actually_execute |
| S8-UG-5 | Must | PASSED | Security practices | [Проверка С8](verification/sprint8_documentation.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s8_documentation.FinalDocumentationTests.test_api_fenced_python_examples_actually_execute |
| S8-UG-6 | Must | PASSED | Concise CLI reference | [Проверка С8](verification/sprint8_documentation.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s8_documentation.FinalDocumentationTests.test_api_fenced_python_examples_actually_execute |
| S8-UG-7 | Should | PASSED | OpenSSL/GPG comparison | [Проверка С8](verification/sprint8_documentation.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s8_documentation.FinalDocumentationTests.test_api_fenced_python_examples_actually_execute |
| S8-QA-1 | Must | PASSED | Cryptographic/security review and minimal proven fixes | [Проверка С8](verification/sprint8_security_audit.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s8_documentation.FinalDocumentationTests.test_api_fenced_python_examples_actually_execute |
| S8-QA-2 | Must | PASSED | Bounds, resource and failure-state review | [Проверка С8](verification/sprint8_security_audit.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s8_documentation.FinalDocumentationTests.test_api_fenced_python_examples_actually_execute |
| S8-QA-3 | Must | PASSED | Pin/document all external dependencies and tools | [Проверка С8](verification/sprint8_security_audit.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s8_documentation.FinalDocumentationTests.test_api_fenced_python_examples_actually_execute |
| S8-QA-4 | Must | PASSED | Create CHANGELOG.md | [Проверка С8](verification/sprint8_security_audit.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s8_documentation.FinalDocumentationTests.test_api_fenced_python_examples_actually_execute |
| S8-QA-5 | Should | PASSED | Create CONTRIBUTING.md | [Проверка С8](verification/sprint8_security_audit.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s8_documentation.FinalDocumentationTests.test_api_fenced_python_examples_actually_execute |
| S8-QA-6 | Should | PASSED | Create SECURITY.md | [Проверка С8](verification/sprint8_security_audit.json), [финальный прогон](verification/sprint8_tests_final.json); tests.integration.test_s8_documentation.FinalDocumentationTests.test_api_fenced_python_examples_actually_execute |

В таблице описание реализации сокращено для чтения; полный исходный текст с каждым подпунктом, все test IDs, старые и новые доказательства без сокращения находятся в sprint8_all_requirements.json. Для STS/гигабайтных/1M проверок ссылка на финальную регрессию означает проверку сохранённого доказательства, не новый тяжёлый запуск.

## Git и полный состав изменений С8

Веткаmaster. HEAD/master/origin/master/фактический GitHub master совпадают с опубликованным С7 `a0f3223baef286e43720199fcb0d00fdf81154ac`. Новых коммитов/push нет; staging пуст. Изменено14 отслеживаемых файлов,новых61 без учёта68 прежних локальных результатов. Их список/состояние — [Git JSON](verification/sprint8_git_state.json),[заключительная проверка](verification/sprint8_final_review.json).

Изменённые отслеживаемые файлы:

- `ARCHITECTURE.md`
- `IMPLEMENTATION_PLAN.md`
- `PROGRESS_CHECKPOINT.md`
- `README.md`
- `REQUIREMENTS_CONFLICTS.md`
- `REQUIREMENTS_MATRIX.md`
- `STAGE3_PROGRESS.md`
- `TESTING.md`
- `src/cryptocore/cli.py`
- `src/cryptocore/dgst.py`
- `src/cryptocore/file_io.py`
- `tests/integration/test_s5_evidence.py`
- `tests/integration/test_s6_evidence.py`
- `tests/integration/test_s7_evidence.py`

Новые файлы С8 (включая небольшие доказательства; не означает автоматического добавления всех результатов в будущий коммит):

- `.coveragerc`
- `CHANGELOG.md`
- `CONTRIBUTING.md`
- `DEMO_GUIDE.md`
- `FINAL_ACCEPTANCE_REPORT.md`
- `FINAL_TEST_REPORT.md`
- `SECURITY.md`
- `SPRINT8_CONTRACTS.md`
- `SPRINT8_PLAN.md`
- `SPRINT8_REPORT.md`
- `docs/API.md`
- `docs/DEVELOPMENT.md`
- `docs/USERGUIDE.md`
- `docs/examples/demo.py`
- `requirements-dev.txt`
- `tests/integration/test_s8_documentation.py`
- `tests/integration/test_s8_security.py`
- `tests/unit/test_s8_boundaries.py`
- `tools/audit_final.py`
- `tools/benchmark_final.py`
- `tools/run_coverage_sprint8.py`
- `tools/verify_sprint8_wheel.py`
- `verification/sprint8_all_requirements.json`
- `verification/sprint8_all_requirements_review.json`
- `verification/sprint8_api_inventory.json`
- `verification/sprint8_audit_tool_before.json`
- `verification/sprint8_audit_tool_correction.json`
- `verification/sprint8_baseline.json`
- `verification/sprint8_benchmark.json`
- `verification/sprint8_benchmark_final.json`
- `verification/sprint8_coverage_final.json`
- `verification/sprint8_coverage_initial.json`
- `verification/sprint8_coverage_toolchain.json`
- `verification/sprint8_demo.json`
- `verification/sprint8_demo_final2.json`
- `verification/sprint8_documentation.json`
- `verification/sprint8_documentation_review.json`
- `verification/sprint8_final_review.json`
- `verification/sprint8_functional.json`
- `verification/sprint8_functional.log`
- `verification/sprint8_git_state.json`
- `verification/sprint8_io_fix.json`
- `verification/sprint8_io_fix.log`
- `verification/sprint8_packaging.json`
- `verification/sprint8_packaging_prepared.json`
- `verification/sprint8_packaging_prepared_final2.json`
- `verification/sprint8_parser_before.json`
- `verification/sprint8_parser_fix.json`
- `verification/sprint8_parser_fix.log`
- `verification/sprint8_plan.json`
- `verification/sprint8_preservation.json`
- `verification/sprint8_preservation_review.json`
- `verification/sprint8_requirements.json`
- `verification/sprint8_requirements_review.json`
- `verification/sprint8_security_audit.json`
- `verification/sprint8_security_audit_review.json`
- `verification/sprint8_short_write_before.json`
- `verification/sprint8_tests_final.json`
- `verification/sprint8_tests_final.log`
- `verification/sprint8_tests_initial.json`
- `verification/sprint8_tests_initial.log`

Все68 прежних untracked сохранены по SHA и не добавлены в index. Исходники/тесты/docs/configs готовы к отдельной пользовательской проверке. Среди новых файлов нет виртуальных окружений,бинарных компиляторов,больших выборок или файлов>1МиБ. Сканирование типичных credential-форматов и ручной обзор изменённого кода не обнаружили реальных секретов; тестовые ключи/пароли явно публичные фикстуры. Это не обещание обнаружения любого вида секрета. HTML/XML/process snapshots/wheel/venv остались в игнорируемом artifacts.
