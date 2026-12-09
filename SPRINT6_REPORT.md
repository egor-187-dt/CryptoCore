# Спринт 6 — Encrypt-then-MAC и AES-128-GCM

Дата: 2026-11-25, времена UTC. **27/27 Must и 1/1 Should PASSED по исходному m6 с явно заданными пользователем уточнениями C05/C14/C16/C18.** Накопленно: **126/172 Must, 11/20 Should**, Could не добавлялись. С7–С8 не начаты. Коммит и push не выполнялись.

Важная граница приёмки: C18 расширяет буквальное `MAC(Km,C||AAD)` каноническим представлением, включающим domain/mode/IV/длины. Это прямо предписано текущим заданием пользователя и явно отражено в реестре. **Буквальная совместимость с исходной формулой не заявляется.** Если внешняя приёмка запрещает это уточнение, S6-AEAD-1 становится BLOCKED до согласования; небезопасная legacy-формула не реализована. Подробный разбор исходных формулировок, конкретных пунктов стандартов и критериев: [SPRINT6_CONTRACTS.md](SPRINT6_CONTRACTS.md).

## Исходное состояние и сохранность

Начальный HEAD: `720cc74f13949c01de9aeea7dd9fac0b2ab05e80`, master. До изменений записаны SHA-256 **194 файлов**, включая все **60 прежних untracked verification/**: [baseline](verification/sprint6_baseline.json). Все исходные требования, прежние verification, AES/CSPRNG/padding/режимы/SHA/HMAC/digest IO сохранились побайтово; защищённый набор — **134 файла**. Из прежнего рабочего кода изменён только cli.py, добавлены новые модули. Неизменность проверена в новой полной регрессии и реестре.

Три прежних теста адаптированы к разрешённой эволюции С6, их test IDs сохранены:

- test_s1_cli_io.py: GCM исключён из списка ещё не реализованных режимов; неизвестный режим по-прежнему отклоняется, новый GCM отдельно проверяется положительно и отрицательно.
- test_stage1_audit.py: снят исторический запрет присутствия AEAD/GCM; запрет KDF, аудит библиотечного AES только одного блока и OS CSPRNG сохранены.
- test_s5_evidence.py: прежняя память HMAC привязана к неизменной зависимости HMAC/SHA/digest IO и всем остальным прежним модулям кроме расширенного CLI; исторический cli hash дополнительно сопоставлен с исходной регрессией С5. Новые файлы С6 не делают прежний HMAC-прогон недействительным. Все прежние CLI-тесты выполняются заново.

Исходные тесты не удалены. Все **104 прежних test IDs вошли в новый passed_ids**. STS, гигабайтные SHA и большой HMAC-прогон не повторялись: сохранённая доказательная база проверена, их вычислительные компоненты не менялись.

## Реализация и безопасность

- modes/gcm.py: собственные GF/таблицы, GHASH, J0, inc32, GCTR, AAD/data phases, tag16, безопасное сравнение, пределы длин/блоков и одноразовое состояние. AES берётся только из прежнего AES128.encrypt_block. Готовый GCM — исключительно независимый эталон в тестах.
- aead/encrypt_then_mac.py: композиция всех пяти прежних режимов с собственным HMAC, Ke16/Km32, domain/version и однозначное кодирование. Нет KDF, нового CLI или файлового контейнера EtM.
- aead/file_io.py: binary chunk IO, nonce12/C/tag16, C05 raw-variant, приватный снимок ciphertext, проверка до вычисления plaintext, atomically published output. Проверены подмена исходного файла после проверки, partial read/write, fsync/replace, aliases, очистка ресурсов.
- CLI: --mode gcm, строгий необязательный hex --aad, случайный nonce12, отказ от явного IV на encrypt, сохранение старых режимов/команд, exit0/1/2. У GCM нет PKCS#7.

Установленные границы: plaintext/C <=2^36-32 байт; AAD <=2^61-1 байт; byte nonce 1..2^61-1 байт в API, 12 байт в файле; tag16; gamma budget <=2^32-2 блоков. Проверки максимальных счётчиков — отдельные unit-тесты границ, не подмена ресурсного теста. inc32 допускает модульный переход младших32 бит через ноль, не меняя старших96.

Обычный EtM **не key-committing**: правильный Km с неверным только Ke может дать валидный MAC и неверный plaintext. Этот случай реально продемонстрирован тестом, не объявлен обнаруженным неверным ключом. Неверный Km/оба ключа и подмена аутентифицируемых полей отвергаются до decrypt. Независимость происхождения ключей, уникальность nonce и глобальный бюджет вызовов — обязанности приложения/пользователя, а не вывод из проверок длины или 1000 образцов. Python/table lookup не имеют доказанного constant-time/secure-erasure. Сертификация и replay-защита не заявляются.

## Фактически выполненные тесты

| Запуск | Результат | Время | Доказательство |
| :-- | :-- | --: | :-- |
| Первые функциональные проверки | 16 PASSED, без ошибок/пропусков | 38.249 с | [initial](verification/sprint6_functional_initial.json) |
| Функциональные + завершённое resource evidence | 21 PASSED, без ошибок/пропусков | 39.632 с | [functional](verification/sprint6_functional.json) |
| Первая полная регрессия | 125 PASSED, 1 FAILED: старый запрет каталогов С6 | 169.374 с | [сохранённый неуспешный запуск](verification/sprint6_regression.json) |
| **Финальная полная регрессия из отдельного wheel** | **126 PASSED / 0 FAILED / 0 ERROR / 0 SKIPPED** | **197.816 с** | [JSON](verification/sprint6_wheel_tests.json), [лог](verification/sprint6_wheel_tests.log) |

Финальный набор содержит **104 прежних + 22 новых test methods**. Число KAT/подслучаев ниже не прибавляется к числу unittest methods. После исправления старого запрета дополнительно реально пройдены 7 затронутых проверок, затем полная wheel-регрессия. Ни один провал не скрыт и не превращён в skip/xfail.

## Официальные NIST KAT и независимые эталоны

Официальный [NIST CAVP GCM archive](https://csrc.nist.gov/CSRC/media/Projects/Cryptographic-Algorithm-Validation-Program/documents/mac/gcmtestvectors.zip), SHA-256 `f9fc479e134cde2980b3bb7cddbcb567b2cd96fd753835243ed067699f26a023`. Включены **все 2250 записей поддерживаемой области AES-128/tag128** из gcmEncryptExtIV128.rsp и gcmDecrypt128.rsp:

- **1125 encrypt KAT PASSED**.
- **535 успешных decrypt KAT PASSED**.
- **590 официальных FAIL-векторов корректно отвергнуты**; это успешная проверка ожидаемого отказа, не 590 сбоев реализации.
- Официальные nonce: 1/12/128 байт; plaintext/C: 0/13/16/32/51; AAD: 0/16/20/48/90. Длины каждого поля сверены с параметрами секции.
- AES192/256 и укороченные теги не поддерживаются и явно исключены из области, не объявлены пройденными.

Fixture и происхождение: [nist_gcm.json](tests/vectors/nist_gcm.json), [SHA/источники](tests/vectors/nist_gcm_sources.json); процедура tools/prepare_gcm_vectors.py. Оригинальный ZIP локально в artifacts. Стандарт SP800-38D — спецификация алгоритма, ответы взяты из официального CAVP, а не выдуманы по иллюстрациям m6.

Дополнительно: 60 независимых потоковых случаев против PyCryptodome и OpenSSL EVP с nonce 1/8/12/13/16/128 байт, разные длины/разбиения; **752 побитовых подмены** nonce/C/tag/AAD/key отвергнуты. Для EtM: **40 случаев** по пяти режимам/граничным размерам с независимым HMAC канонических байтов; **576 побитовых подмен** и дополнительные усечения/неверные ключи/режим/границы. 1000 реально выполненных CLI workflows дали 1000 уникальных nonce12. CLI также отверг 66 повреждённых файловых случаев с новым/существующим выходом и 9 неверных наборов аргументов.

С1–С5 вновь прошли AES/OpenSSL, PKCS#7, CSPRNG, 366 SHA Short/Long KAT и Monte Carlo, RFC4231 случаи1–7, HMAC/CLI/file safety. Это новые обычные тесты; проверки сохранённых STS/large evidence не выдаются за новые тяжёлые прогоны.

## OpenSSL EVP — S6-TEST-8

Реально использована `C:/Program Files/Git/mingw64/bin/libcrypto-3-x64.dll`, **OpenSSL 3.5.3**, SHA-256 `28fd020e3aa36258a7b05b3b6d3ae1a16c4a90777fdc13c513173519bd3bc617`. Адаптер tests/openssl_evp.py задаёт C ABI и вызывает EVP с AES-128-GCM и проверкой DecryptFinal. Нет подмены команды enc библиотекой проекта.

**60 API-случаев в обоих направлениях** и **12 CLI-сочетаний данных/AAD**, включая генерацию внешнего C/tag и приём CryptoCore в prefixed/raw формах. Тот же независимый EVP вычислил resource oracle. Системное ПО/PATH не менялись. Ошибка адаптера является реальной ошибкой теста, не skip.

## Настоящий ресурсный тест AAD — S6-TEST-7

Сначала пилот 1 МиБ: 0.278401 с на обе фазы; прогноз полного прогона **26.726 с** зафиксирован до запуска. Проверено свободное место около69 ГБ. Затем создан и полностью прочитан новый файл `artifacts/sprint6/memory/full/aad.bin`, не переиспользован старый результат HMAC.

| Параметр | Фактическое значение |
| :-- | :-- |
| AAD | **100 663 297 байт (96 МиБ + 1)** |
| Генерация | Реальные bytes(range(256)) с повтором; порции65536 |
| SHA-256 файла | `0950ed8ab82ba8d359c35cfed7c1700236616dcb6ac0eda8248c98bd7146a173` |
| Лимит процесса | **67 108 864 байт (64 МиБ)**, Windows Job Object до GO |
| Проверка лимита | Реальная попытка выделить128 МиБ отклонена MemoryError |
| Encrypt AAD | **100 663 297 байт**, 1537 чтений, **11.020879 с** |
| Decrypt AAD | **100 663 297 байт**, 1537 чтений, **10.504731 с** |
| Итого actual API | **21.532093 с**, суммарно201 326 594 байт AAD |
| Coordinator wall | 22.021571 с |
| Максимальная порция / хвост | 65536 / 1 байт |
| Peak working set | **25 120 768 байт (23.957 МиБ)** |
| Peak private commit | **16 457 728 байт (15.695 МиБ)** |
| Тег | `dc030787e28762f762301e55fab4782a` |
| Независимое сравнение | Полные ciphertext/tag совпали с OpenSSL EVP; decrypted message совпал |

Это AAD больше доступной **процессу** памяти, не больше всей физической RAM ноутбука. AAD реально прочитан и GHASH-обработан дважды; счётчик длины не имитирует вход. Тестируется потоковый API, не огромный CLI argv. Контрольные суммы зависимостей связывают прогон с текущим GCM. Запрос предотвращения сна установлен и снят без изменения системных настроек.

[Пилот](verification/sprint6_memory_pilot.json), [предварительный протокол](verification/sprint6_memory_protocol.json), [полный результат](verification/sprint6_memory_full.json). Повторять завершённый resource run без диагностической причины не требуется.

## Производительность

[Воспроизводимый benchmark](verification/sprint6_benchmark.json), Python3.14.0 / Windows11 / AMD64. На4096 GF-произведениях: bit-serial 0.108711 с, равнозначные таблицы 0.006569 с, **16.55×**; построение таблиц0.000429 с. Это сравнение двух проверенных способов умножения, не изменение математического алгоритма или библиотечная подмена.

На1 048 576 байтах: собственное GCM-шифрование0.396599 с (**2.644 МБ/с**), AAD0.109505 с (**9.576 МБ/с**). Полный resource прогон выше — отдельное фактическое измерение, не экстраполяция. После получения результата GCM не изменялся, повторные тяжёлые прогоны не потребовались.

## Wheel и команды документации

Свежий `cryptocore-0.2.0-py3-none-any.whl`, **36 295 байт**, SHA-256 `b794639e3623592b3983bae5de9b7e58a6284012d7821a043ce0ea3296f22d81`. Установлен offline в отдельный venv внутри artifacts/sprint6/packaging. **29 исходных Python-файлов совпали с архивом**; импорт идёт из установленного site-packages, не editable src. pip check успешен; дополнительно15 API GCM,1 EtM, CLI roundtrip и отказ на подмену. Весь набор126 выполнен этим Python и его console entry point. [Отчёт](verification/sprint6_packaging.json).

README/метаданные пакета актуализированы до0.2.0, больше не описывают пакет только как AES CLI. Новые команды README реально выполнены, включая корректный hex с неверным AAD: [примеры](verification/sprint6_readme_examples.json). Исторические отчёты не переписаны: к устаревшим Git-статусам добавлены датированные пояснения.

## Обнаруженные проблемы и ограничения приёмки

1. Первая версия нового парсера CAVP неверно относила последний record к следующей секции. Исправлено завершение записи перед изменением параметров; корректный набор2250 прошёл проверки размеров и KAT. Неверный промежуточный fixture сохранён только в artifacts и не используется. HTTP403 с обычным Python User-Agent устранён явным User-Agent при HTTPS-загрузке с того же официального URL.
2. Первый полный запуск нашёл устаревший запрет GCM/AEAD в тесте С1. Исправлена только граница разрешённого спринта, затем затронутые7 и полные126 тестов пройдены. Неуспешный результат сохранён.
3. C18 оценивается по прямому уточнению пользователя, не выдаётся за буквальную исходную формулу; обычный EtM не key-committing. См. условия в начале отчёта.
4. Нет глобального nonce ledger, FIPS-сертификации, гарантированной очистки ключей или constant-time Python. Учёт бюджета/ротация ключей и ограничения argv документированы.

Незакрытых Must/Should С6 **в согласованном рабочем объёме нет**. Противоречие C19 будущего С7 остаётся: SHA256 против SHA1-векторов RFC6070; С7 не начинался.

## Реестр каждого требования

Все28 полных ID, реализация, конкретные прошедшие test IDs и ссылки на фактические запуски: [sprint6_requirements.json](verification/sprint6_requirements.json). Таблица ниже формируется из этого реестра; оригинальные ID/приоритеты/подпункты матрицы сохранены.

| ID | Priority | Status | Implemented; passed test IDs |
| :-- | :-- | :-- | :-- |
| S6-STR-1 | Must | PASSED | Previous 104 tests passed; original requirements, evidence and crypto core hashes retained<br>`tests.integration.test_s6_evidence.Sprint6EvidenceTests.test_previous_evidence_requirements_and_core_preserved`<br>`tests.integration.test_s6_evidence.Sprint6EvidenceTests.test_all_previous_104_test_ids_retained`<br>[actual run](verification/sprint6_wheel_tests.json) |
| S6-STR-2 | Must | PASSED | Own GCM plus aead/EtM and file workflow included in installed wheel<br>`tests.integration.test_s6_evidence.Sprint6EvidenceTests.test_official_fixture_integrity_and_own_runtime`<br>[actual run](verification/sprint6_wheel_tests.json) |
| S6-STR-3 | Must | PASSED | README and dedicated GCM/EtM contracts, examples, failure/security documentation<br>`tests.integration.test_s6_cli_io.GCMFileTests.test_cli_roundtrip_explicit_nonce_and_openssl_both_directions`<br>[actual run](verification/sprint6_wheel_tests.json) |
| S6-STR-4 | Must | PASSED | Fresh offline wheel installation; all runtime Python files match archive<br>`tests.integration.test_s6_evidence.Sprint6EvidenceTests.test_official_fixture_integrity_and_own_runtime`<br>[actual run](verification/sprint6_wheel_tests.json) |
| S6-CLI-1 | Must | PASSED | --mode gcm on actual installed console entry point<br>`tests.integration.test_s6_cli_io.GCMFileTests.test_cli_roundtrip_explicit_nonce_and_openssl_both_directions`<br>[actual run](verification/sprint6_wheel_tests.json) |
| S6-CLI-2 | Must | PASSED | Strict optional hex --aad, empty default; rejected on other modes<br>`tests.integration.test_s6_cli_io.GCMFileTests.test_invalid_arguments_and_no_new_commands`<br>`tests.integration.test_s6_cli_io.GCMFileTests.test_cli_roundtrip_explicit_nonce_and_openssl_both_directions`<br>[actual run](verification/sprint6_wheel_tests.json) |
| S6-CLI-3 | Must | PASSED | Random CSPRNG nonce12 prefix; no explicit encrypt IV<br>`tests.integration.test_s6_cli_io.GCMFileTests.test_1000_random_nonce_prefixes_and_generated_key`<br>`tests.integration.test_s6_cli_io.GCMFileTests.test_invalid_arguments_and_no_new_commands`<br>[actual run](verification/sprint6_wheel_tests.json) |
| S6-CLI-4 | Must | PASSED | C05 explicit: prefix12 without --iv, raw C/tag with --iv; no heuristics<br>`tests.integration.test_s6_cli_io.GCMFileTests.test_cli_roundtrip_explicit_nonce_and_openssl_both_directions`<br>`tests.integration.test_s6_cli_io.GCMFileTests.test_authentication_failures_preserve_output_and_hide_plaintext`<br>[actual run](verification/sprint6_wheel_tests.json) |
| S6-CLI-5 | Must | PASSED | Authentication failure returns 1, no stdout/plaintext, preserves output<br>`tests.integration.test_s6_cli_io.GCMFileTests.test_authentication_failures_preserve_output_and_hide_plaintext`<br>[actual run](verification/sprint6_wheel_tests.json) |
| S6-AEAD-1 | Must | PASSED | Own HMAC EtM with separate Ke16/Km32 and full tag32; explicitly requested C18 canonical extension, NOT literal MAC(C∥AAD)<br>`tests.unit.test_s6_etm.EtMTests.test_all_modes_empty_and_boundary_messages`<br>`tests.unit.test_s6_etm.EtMTests.test_unambiguous_boundaries_and_independent_key_contract`<br>[actual run](verification/sprint6_wheel_tests.json) |
| S6-AEAD-2 | Must | PASSED | Own GCM SP800-38D with single-block AES only<br>`tests.unit.test_s6_gcm.GCMTests.test_official_nist_full_tag_vectors`<br>`tests.integration.test_s6_evidence.Sprint6EvidenceTests.test_official_fixture_integrity_and_own_runtime`<br>[actual run](verification/sprint6_wheel_tests.json) |
| S6-AEAD-3 | Must | PASSED | GF polynomial/table multiplier verified against Algorithm1; actual performance benchmark<br>`tests.unit.test_s6_gcm.GCMTests.test_field_tables_and_inc32`<br>[actual run](verification/sprint6_wheel_tests.json) |
| S6-AEAD-4 | Must | PASSED | Variable nonces/J0, arbitrary allowed AAD/message byte lengths; streaming/limits<br>`tests.unit.test_s6_gcm.GCMTests.test_stream_partitions_against_independent_implementations`<br>`tests.unit.test_s6_gcm.GCMTests.test_lengths_types_and_terminal_states`<br>`tests.integration.test_s6_evidence.Sprint6EvidenceTests.test_completed_real_aad_larger_than_process_memory`<br>[actual run](verification/sprint6_wheel_tests.json) |
| S6-AEAD-5 | Must | PASSED | Full tag16, nonce12/C/tag16 file; no PKCS7<br>`tests.integration.test_s6_cli_io.GCMFileTests.test_cli_roundtrip_explicit_nonce_and_openssl_both_directions`<br>[actual run](verification/sprint6_wheel_tests.json) |
| S6-AEAD-6 | Must | PASSED | No plaintext before tag; same private ciphertext snapshot decrypted<br>`tests.unit.test_s6_gcm.GCMTests.test_no_plaintext_before_verify_and_cleanup`<br>`tests.integration.test_s6_cli_io.GCMFileTests.test_no_output_temporary_before_tag_and_input_mutation_snapshot`<br>[actual run](verification/sprint6_wheel_tests.json) |
| S6-IO-1 | Must | PASSED | Binary nonce12/C/tag16 writer<br>`tests.integration.test_s6_cli_io.GCMFileTests.test_cli_roundtrip_explicit_nonce_and_openssl_both_directions`<br>[actual run](verification/sprint6_wheel_tests.json) |
| S6-IO-2 | Must | PASSED | Binary parser with explicit C05 raw variant and truncated input rejection<br>`tests.integration.test_s6_cli_io.GCMFileTests.test_cli_roundtrip_explicit_nonce_and_openssl_both_directions`<br>`tests.integration.test_s6_cli_io.GCMFileTests.test_authentication_failures_preserve_output_and_hide_plaintext`<br>[actual run](verification/sprint6_wheel_tests.json) |
| S6-IO-3 | Must | PASSED | No output created before authentication; cleanup/preserve on all tested IO failures<br>`tests.integration.test_s6_cli_io.GCMFileTests.test_no_output_temporary_before_tag_and_input_mutation_snapshot`<br>`tests.integration.test_s6_cli_io.GCMFileTests.test_filesystem_errors_cleanup_and_input_aliases`<br>`tests.integration.test_s6_cli_io.GCMFileTests.test_partial_reads_writes_and_output_failure_cleanup`<br>[actual run](verification/sprint6_wheel_tests.json) |
| S6-IO-4 | Must | PASSED | Bytes/chunk AAD API; CLI hex decoded strictly to bytes<br>`tests.unit.test_s6_gcm.GCMTests.test_stream_partitions_against_independent_implementations`<br>`tests.integration.test_s6_evidence.Sprint6EvidenceTests.test_completed_real_aad_larger_than_process_memory`<br>[actual run](verification/sprint6_wheel_tests.json) |
| S6-TEST-1 | Must | PASSED | All 2250 official AES128/full-tag CAVP records<br>`tests.unit.test_s6_gcm.GCMTests.test_official_nist_full_tag_vectors`<br>`tests.integration.test_s6_evidence.Sprint6EvidenceTests.test_official_fixture_integrity_and_own_runtime`<br>[actual run](verification/sprint6_wheel_tests.json) |
| S6-TEST-2 | Must | PASSED | API and actual CLI roundtrips, empty/boundary/multichunk data<br>`tests.unit.test_s6_gcm.GCMTests.test_stream_partitions_against_independent_implementations`<br>`tests.integration.test_s6_cli_io.GCMFileTests.test_cli_roundtrip_explicit_nonce_and_openssl_both_directions`<br>[actual run](verification/sprint6_wheel_tests.json) |
| S6-TEST-3 | Must | PASSED | Wrong but valid hex AAD fails authentication with no plaintext<br>`tests.integration.test_s6_cli_io.GCMFileTests.test_authentication_failures_preserve_output_and_hide_plaintext`<br>`tests.unit.test_s6_gcm.GCMTests.test_every_bit_tampering_and_wrong_key`<br>[actual run](verification/sprint6_wheel_tests.json) |
| S6-TEST-4 | Must | PASSED | Every bit of sample nonce/C/AAD/tag/key tested; CLI failures preserve files<br>`tests.unit.test_s6_gcm.GCMTests.test_every_bit_tampering_and_wrong_key`<br>`tests.integration.test_s6_cli_io.GCMFileTests.test_authentication_failures_preserve_output_and_hide_plaintext`<br>[actual run](verification/sprint6_wheel_tests.json) |
| S6-TEST-5 | Must | PASSED | 1000 actual encrypt workflows produce 1000 unique nonce12; empirical only<br>`tests.integration.test_s6_cli_io.GCMFileTests.test_1000_random_nonce_prefixes_and_generated_key`<br>[actual run](verification/sprint6_wheel_tests.json) |
| S6-TEST-6 | Must | PASSED | Empty AAD and empty plaintext checked against official/independent references<br>`tests.unit.test_s6_gcm.GCMTests.test_official_nist_full_tag_vectors`<br>`tests.unit.test_s6_gcm.GCMTests.test_stream_partitions_against_independent_implementations`<br>[actual run](verification/sprint6_wheel_tests.json) |
| S6-TEST-7 | Must | PASSED | Real 100663297-byte AAD in both phases under enforced 67108864-byte process limit; OpenSSL EVP tag equality<br>`tests.integration.test_s6_evidence.Sprint6EvidenceTests.test_completed_real_aad_larger_than_process_memory`<br>[actual run](verification/sprint6_wheel_tests.json) |
| S6-TEST-8 | Should | PASSED | Real independent OpenSSL EVP AES128-GCM in both directions via test-only ctypes C ABI<br>`tests.unit.test_s6_gcm.GCMTests.test_stream_partitions_against_independent_implementations`<br>`tests.integration.test_s6_cli_io.GCMFileTests.test_cli_roundtrip_explicit_nonce_and_openssl_both_directions`<br>[actual run](verification/sprint6_wheel_tests.json) |
| S6-TEST-9 | Must | PASSED | EtM all five existing modes, independent canonical HMAC oracle, tampering/truncation/no decrypt before MAC<br>`tests.unit.test_s6_etm.EtMTests.test_all_modes_empty_and_boundary_messages`<br>`tests.unit.test_s6_etm.EtMTests.test_tampering_and_no_decrypt_before_mac`<br>`tests.unit.test_s6_etm.EtMTests.test_unambiguous_boundaries_and_independent_key_contract`<br>[actual run](verification/sprint6_wheel_tests.json) |


## Повторение

```powershell
.\.venv\Scripts\python.exe tests/run_tests.py --report verification/sprint6_repeat.json
```

Для первого полного воспроизведения в отдельной копии без уже занятых S6 report/work путей:

```powershell
.\.venv\Scripts\python.exe tools/prepare_gcm_vectors.py
.\.venv\Scripts\python.exe tools/verify_gcm_memory.py --pilot
.\.venv\Scripts\python.exe tools/verify_gcm_memory.py --full
.\.venv\Scripts\python.exe tools/benchmark_gcm.py
.\.venv\Scripts\python.exe tools/verify_sprint6_wheel.py
.\.venv\Scripts\python.exe tools/audit_sprint6.py
```

Подготовку fixtures выполняйте только при их отсутствии; если они уже есть, проверяется опубликованный SHA, их не нужно заменять. Tools отказываются перезаписывать прежние результаты. Для аудита нужен также сохранённый baseline и результат команд README; это отдельные входные доказательства, не создаваемые audit_sprint6.py автоматически. Настройка независимого EVP и внешних проверок прежних спринтов: [TESTING.md](TESTING.md). Восстановленные локальные доказательства STS сохраняются, их отсутствие не объявляется успехом.

## Состав изменений и Git

Рабочее дерево содержит реализацию С6; HEAD остаётся `720cc74f13949c01de9aeea7dd9fac0b2ab05e80`. Коммит, push, reset и clean не выполнялись. Старые60 untracked результатов сохранены. Полный фактический список изменённых/новых файлов и итоговые проверки сохранности: [sprint6_final_review.json](verification/sprint6_final_review.json). Алгоритмы предыдущих спринтов не переписывались; С7–С8 не реализованы.
