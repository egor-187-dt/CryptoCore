# Спринт 7 — PBKDF2-HMAC-SHA256 и иерархия ключей

2026-11-30, Python 3.14.0, Windows 11, AMD Ryzen 7 5800U (8 ядер/16 потоков). Исходная база: master, опубликованный С6 `845033f6f5894b97b0ec56047a1f428294f7bdc6`; [baseline](verification/sprint7_baseline.json) содержит SHA-256 231 файла, прежнюю регрессию 126 тестов и полный список 60 локальных результатов.

Итог: **22/22 Must, 3/3 Should PASSED по исходному ТЗ и явным уточнениям пользователя; 0/1 Could (отложен, NOT_VERIFIED).** FAILED/BLOCKED/NOT_VERIFIED среди Must/Should нет. Накопленно **148/172 Must, 14/20 Should, 0/7 Could**. Технических блокеров нет; C19 требует явного учёта при преподавательской приёмке. Спринт 8 готов к отдельному согласованию и не начат.

Финальная новая регрессия отдельного установленного wheel: **151 PASSED / 0 FAILED / 0 ERROR / 0 SKIPPED**, 514.457429 с. Все прежние126 test IDs действительно прошли в этом запуске. [Протокол и source SHA113 файлов](verification/sprint7_wheel_tests.json), [точный лог](verification/sprint7_wheel_tests.log), [реестр 26 требований](verification/sprint7_requirements.json).

Wheel `cryptocore-0.3.0-py3-none-any.whl`: 42789 байт, SHA256 `4553d267314a76fc0e08af8d81a21e306f2ae24763c29a2e2f77a512bd5a48d7`. Все35 исходных .py совпали побайтово. Отдельный venv, offline install, pip check, API site-packages/version/9 размеров, реальные CLI и два документированных RFC-примера, полный набор151 — PASSED; [packaging](verification/sprint7_packaging.json). Старый полный запуск126 не выдаётся за новый.

## Реализация

- `cryptocore.kdf.pbkdf2_hmac_sha256(password, salt, iterations, dklen)` реализует RFC2898/8018 §5.2 на собственном HMAC С5 и SHA256 С4; полные итерации, XOR, u32 big-endian, несколько блоков и усечение.
- `cryptocore.kdf.derive_key(master_key, context, length)` — заданная преподавателем HMAC(master, UTF8(context)∥u32be(counter)) с 1, не HKDF. Разные назначения требуют разных контекстов; примеры Ke16/Km32 интегрируются с прежним EtM.
- `derive.py` добавляет отдельный строгий парсер и UTF8 без нормализации. API принимает bytes; пустые/бинарные password/salt вычислительно допустимы. Диапазон итераций 1…1000000 согласован пользователем; default100000, length32, algorithm pbkdf2.
- `kdf_io.py` публикует ровно DK как сырые байты через temp/fsync/replace. Salt в файл не добавляется; обязательный stdout с двумя пробелами сохраняется и при output. Неполная запись, ошибки fsync/replace/создания временного файла не повреждают прежний результат.
- Версия metadata и `__version__` согласована: 0.3.0; новые подпакеты обнаруживаются setuptools автоматически. Новые системные зависимости, форматы GCM/EtM и алгоритмы С8 не добавлены.

Границы: положительные целые параметры, bool отклоняется, dkLen≤137438953440, типы проверяются до PRF/дорогой работы, нормативно допустимый огромный выход может вызвать MemoryError. Подготовленное HMAC-состояние копируется; история U1…Uc не хранится. SHA256/HMAC и прежние криптоалгоритмы не менялись.

## Фактические проверки

Первый запуск новых тестов: [sprint7_functional.json](verification/sprint7_functional.json), **25 PASSED, 0 FAILED, 0 ERROR, 0 SKIPPED**, 110.513 с. После него дополнен сценарий инъекции неполной записи; этот сценарий отдельно повторно пройден, окончательная версия входит в полную регрессию wheel. Исторический запуск не выдаётся за проверку последующих изменений.

Новые тесты проверяют каждую длину DK 1…100; границы 31/32/33/63/64/65; пустые/бинарные/длинные пароли (включая >64 байт), salt различной длины; повторяемость; ошибки типов, диапазона c, счётчика и нормативной длины; иерархию с многоблочным выходом, Unicode, различием нормализованного/ненормализованного контекста, префиксным свойством одного контекста; CLI Unicode/спецсимволы, default100000/32, strict hex, явный empty против omission, ошибки файлов/ресурсов, сохранность данных и отсутствие секрета в диагностике. У верхнего нормативного dkLen проверяется валидация с контролируемым MemoryError, а не реальное выделение 128 ГиБ.

### Официальные векторы

Оба PBKDF2-HMAC-SHA256-вектора [RFC7914 §11](https://www.rfc-editor.org/rfc/rfc7914.html#section-11) реально рассчитаны полностью: passwd/salt/c1/dk64 и Password/NaCl/c80000/dk64. Результаты совпали с опубликованными 64 байтами и независимым hashlib. [Fixture](tests/vectors/rfc7914_pbkdf2_sha256.json), [происхождение](verification/sprint7_vectors.json). Исходный RFC загружен с rfc-editor.org, SHA256 `df55932f8b6a5d271f36a634d91a25903724e189ba6c120bf7257cd47f10b197`; fixture SHA256 `94cdbde08678b4da67e18386a1744947651f75bfa882b451f8b47deb2fcef005`.

Это согласованный C19, **не** прохождение несовместимых SHA1-векторов RFC6070; учесть при преподавательской приёмке и будущем S8-TEST-2. SHA1/scrypt не реализованы.

### OpenSSL

Реально обнаружен `C:\Program Files\Git\usr\bin\openssl.exe`, OpenSSL 3.5.3 (16 Sep 2025). Выполнены version и kdf -help. Четыре набора PBKDF2 с явными SHA256, hexpass/hexsalt, iter, keylen, -binary совпали побайтово с CryptoCore и hashlib: обычный пароль, бинарные NUL/0xff, длинный HMAC-ключ, пустые входы; выходы 1/32/33/65 байт. Локальный профиль `-provider default -kdfopt pkcs5:1` нужен для коротких публичных вычислительных векторов. Глобальные настройки OpenSSL не менялись, сертификация не заявляется. Команды и точные результаты сохранены в metrics.s7_openssl тестовых JSON.

### Salt

**1000 настоящих вызовов существующего CSPRNG по 16 байт, 1000 различных значений**; отдельно 3 настоящих вызова derive без salt, каждый ключ независимо проверен по выведенному salt. Тысяча PBKDF2 ради проверки RNG не запускалась. Это эмпирическая проверка выборки, не математическое доказательство случайности/невозможности коллизий.

## Производительность и память

Публичный password в hex: `43727970746f436f7265205337207075626c69632062656e63686d61726b2070617373776f7264`; salt `000102030405060708090a0b0c0d0e0f`, dkLen=32. Фактические последовательные процессы, независимый hashlib-эталон, без подмены рабочего кода, измерение Windows PeakWorkingSetSize/PeakPagefileUsage. Полные версия Python/ОС/CPU и параметры — в каждом JSON, оборудование — [sprint7_hardware.json](verification/sprint7_hardware.json).

| Итерации | Фактическое время, с | Peak working set, байт (МиБ) | Peak private commit, байт | Независимое сравнение |
| ---: | ---: | ---: | ---: | :--- |
| 10000 | 3.392502 | 23257088 (22.180) | 15171584 | совпало |
| 100000 | 37.100723 | 23461888 (22.375) | 15491072 | совпало |
| 1000000 | 353.136596 | 23199744 (22.125) | 15007744 | совпало |

[Протокол и предварительная оценка](verification/sprint7_benchmark_final_20261130_protocol.json), [сводка](verification/sprint7_benchmark_final_20261130_summary.json), отдельные результаты `_10000.json`, `_100000.json`, `_1000000.json`. На время выполнения запрошено удержание системы от сна через существующий prevent_sleep, флаг освобождён после проверки. Системные настройки не менялись. 1M выполнен целиком, не экстраполирован. 2M не рассчитывался по явному решению пользователя.

Дополнительные фактические замеры разных длин при c=10000: dkLen16 — 3.415611 с/28168192 байт peak, dkLen33 — 6.988808 с/27914240 байт, dkLen64 — 6.773662 с/28307456 байт. Все три совпали с hashlib; [протокол](verification/sprint7_benchmark_lengths.json). 33 и64 байта требуют два выходных блока,16 — один. Пик до27 МиБ в этом отдельном измерительном процессе включает иной набор импортов самого инструмента; он не подменяет сопоставимую основную серию32 байта. Замеры выполнены последовательно после завершения регрессии; успешный1M повторно не запускался.

Более ранние завершённые замеры 25 ноября (2.487/24.891/240.871 с) сохранены под исходными именами. После уточнения границы валидации произведены новые окончательные расчёты с контрольными суммами актуального кода. Разница времени не объявляется доказанной регрессией/оптимизацией: это разные запуски на ноутбуке. Ускорение достигается только переиспользованием подготовленного собственного HMAC через copy, не заменой SHA/HMAC библиотекой. Без несуществующего SLA. Стоимость растёт примерно как c×ceil(dkLen/32), память — с входами и выходом, не с историей U. Пик процесса не равен суммарной памяти ОС.

## Безопасность и уточнения

[SPRINT7_CONTRACTS.md](SPRINT7_CONTRACTS.md) отдельно фиксирует C02/C09/C12/C17/C19/C20/C21/C25/C26/C28 и прямой диапазон 1…1M. Верхняя граница — решение пользователя, не дословное ограничение исходного RFC/ТЗ. Исходный m7 и остальные требования не менялись. Could S7-CLI-5 отложен, чтение пароля из файла/окружения не добавлено.

Очистка — доступная: mutable bytearray результата обнуляется в finally также при исключениях, рабочие ссылки и принадлежащая диспетчеру копия argv освобождаются, Namespace.password очищается после UTF8. Диагностика не содержит пароль/вычисленный ключ; тестовые отчёты содержат только явно публичные фикстуры. Исходный argv, shell history, immutable-копии, Python HMAC/SHA-состояния и возвращаемый DK нельзя считать гарантированно стёртыми. Обязательный stdout раскрывает ключ терминалу даже при output. Constant-time всей реализации не заявляется. Default100000 — учебное значение, не универсальный безопасный минимум. Изменение длины без смены context не разделяет ключи, абсолютная невозможность коллизий не утверждается.

## Исправления и сохранность прошлых этапов

Исправлена устаревшая версия `__version__=0.1.0` при прошлой metadata0.2.0: обе теперь 0.3.0. В двух старых evidence-тестах нормализуется **только точная строка версии** обратно к исторической перед сравнением SHA256 всех остальных байтов; проверки измеренных криптомодулей, лимитов памяти и прежних отчётов сохранены. В test_stage1_audit удалён только исторический запрет появления каталога kdf; проверки единственного библиотечного AES-блока и OS RNG не ослаблены. Все старые 126 test IDs сохраняются. Тесты не удалялись, skip/xfail не добавлялись.

Проверены все 9 исходных документов и 60 прежних untracked по baseline SHA; прежние verification/результаты не переписывались. Старые STS/гигабайтные SHA/HMAC/GCM-ресурсные доказательства проверяются по исходным хешам и содержимому, сами тяжёлые эксперименты не повторялись, поскольку их криптографические зависимости не изменены.

## Повторение и Git

Процедура: [TESTING.md](TESTING.md), публичные проверенные команды/API: [KDF.md](KDF.md). Скрипты отказываются перезаписывать существующие результаты. Для повторения используйте новые имена/отдельную папку после изучения сохранённых данных; успешный 1M без причины не повторяйте.

Работа остаётся незакоммиченной на master/845033f. HEAD, master, origin/master и фактический GitHub master подтверждены равными исходному845033f; С7 ещё не опубликован. Новые коммиты и push не выполнялись; С8 не начинался. Полный состав изменений и конечная проверка сохранности фиксируются в verification/sprint7_final_review.json. Регрессия, wheel, дополнительные замеры и аудит требований завершены без ошибок; технических блокеров нет. Ограничения Python, учебной иерархии, эксплуатационных параметров и преподавательского согласования C19 остаются явно описанными.

## Requirement-by-requirement evidence (all 26 original IDs)

| ID | Priority | Implemented / verified | Status | Exact proof |
| :-- | :-- | :-- | :-- | :-- |
| S7-STR-1 | Must | Previous 126 tests retained; protected algorithms, requirements and evidence preserved | PASSED | [proof](verification/sprint7_wheel_tests.json) `tests.integration.test_s7_evidence.Sprint7EvidenceTests.test_all_previous_126_test_ids_remain`; [proof](verification/sprint7_wheel_tests.json) `tests.integration.test_s7_evidence.Sprint7EvidenceTests.test_previous_algorithms_requirements_and_60_results_preserved` |
| S7-STR-2 | Must | Existing cryptocore namespace, kdf/pbkdf2.py and hierarchy.py | PASSED | [proof](verification/sprint7_wheel_tests.json) `tests.integration.test_s7_evidence.Sprint7EvidenceTests.test_fixture_provenance_and_own_runtime_dependencies` |
| S7-STR-3 | Must | README and KDF.md: CLI, stretching, salt, iterations, hierarchy and security | PASSED | [proof](verification/sprint7_wheel_tests.json) `tests.integration.test_s7_derive.DeriveCLITests.test_unicode_special_password_and_strict_uppercase_salt`; [proof](verification/sprint7_wheel_tests.json) `tests.unit.test_s7_kdf.HierarchyTests.test_separate_keys_integrate_with_unchanged_etm` |
| S7-STR-4 | Must | Wheel includes all source modules byte-for-byte, isolated installation | PASSED | [proof](verification/sprint7_wheel_tests.json) `tests.unit.test_s7_kdf.HierarchyTests.test_reference_multiblock_counter_and_lengths` |
| S7-CLI-1 | Must | Installed derive entry point | PASSED | [proof](verification/sprint7_wheel_tests.json) `tests.integration.test_s7_derive.DeriveCLITests.test_binary_output_only_key_and_stdout_retained` |
| S7-CLI-2 | Must | All specified options; pbkdf2/100000/32 defaults, strict salt, generated salt | PASSED | [proof](verification/sprint7_wheel_tests.json) `tests.integration.test_s7_derive.DeriveCLITests.test_defaults_execute_100000_iterations_and_32_bytes`; [proof](verification/sprint7_wheel_tests.json) `tests.integration.test_s7_derive.DeriveCLITests.test_unicode_special_password_and_strict_uppercase_salt`; [proof](verification/sprint7_wheel_tests.json) `tests.integration.test_s7_derive.DeriveCLITests.test_invalid_arguments_and_no_password_echo`; [proof](verification/sprint7_wheel_tests.json) `tests.integration.test_s7_derive.DeriveCLITests.test_real_1000_random_salts_and_automatic_cli_integration` |
| S7-CLI-3 | Must | Lowercase KEY_HEX, two spaces, SALT_HEX, LF even with output | PASSED | [proof](verification/sprint7_wheel_tests.json) `tests.integration.test_s7_derive.DeriveCLITests.test_binary_output_only_key_and_stdout_retained`; [proof](verification/sprint7_wheel_tests.json) `tests.integration.test_s7_derive.DeriveCLITests.test_empty_password_and_explicit_empty_salt` |
| S7-CLI-4 | Should | Optional output publishes exact binary DK | PASSED | [proof](verification/sprint7_wheel_tests.json) `tests.integration.test_s7_derive.DeriveCLITests.test_binary_output_only_key_and_stdout_retained` |
| S7-KDF-1 | Must | Own PBKDF2 with own HMAC/SHA256; actual 1M, no arbitrary time SLA | PASSED | [proof](verification/sprint7_wheel_tests.json) `tests.integration.test_s7_evidence.Sprint7EvidenceTests.test_fixture_provenance_and_own_runtime_dependencies`; [proof](verification/sprint7_wheel_tests.json) `tests.integration.test_s7_evidence.Sprint7EvidenceTests.test_real_10k_100k_1m_measurements_match_current_kdf`; [proof](verification/sprint7_wheel_tests.json) `tests.unit.test_s7_kdf.PBKDF2Tests.test_rfc7914_both_complete_vectors` |
| S7-KDF-2 | Must | INT32_BE counters, every U iteration, XOR, multi-block concatenation and truncation | PASSED | [proof](verification/sprint7_wheel_tests.json) `tests.unit.test_s7_kdf.PBKDF2Tests.test_all_lengths_1_through_100_and_block_boundaries`; [proof](verification/sprint7_wheel_tests.json) `tests.unit.test_s7_kdf.PBKDF2Tests.test_determinism_and_full_iteration_xor`; [proof](verification/sprint7_wheel_tests.json) `tests.unit.test_s7_kdf.PBKDF2Tests.test_rfc7914_both_complete_vectors` |
| S7-KDF-3 | Must | Bytes inputs: empty/binary/short/long passwords and salts | PASSED | [proof](verification/sprint7_wheel_tests.json) `tests.unit.test_s7_kdf.PBKDF2Tests.test_empty_binary_short_long_passwords_and_salts` |
| S7-KDF-4 | Must | Exact dkLen, 1..100 sweep and boundary/overflow validation | PASSED | [proof](verification/sprint7_wheel_tests.json) `tests.unit.test_s7_kdf.PBKDF2Tests.test_all_lengths_1_through_100_and_block_boundaries`; [proof](verification/sprint7_wheel_tests.json) `tests.unit.test_s7_kdf.PBKDF2Tests.test_types_ranges_and_overflow_before_prf`; [proof](verification/sprint7_wheel_tests.json) `tests.unit.test_s7_kdf.PBKDF2Tests.test_maximum_normative_length_is_validated_without_real_allocation` |
| S7-KDF-5 | Must | Course HMAC context/counter hierarchy, UTF8, nonempty purposes, counter bounds | PASSED | [proof](verification/sprint7_wheel_tests.json) `tests.unit.test_s7_kdf.HierarchyTests.test_reference_multiblock_counter_and_lengths`; [proof](verification/sprint7_wheel_tests.json) `tests.unit.test_s7_kdf.HierarchyTests.test_hierarchy_validation_and_counter_limit`; [proof](verification/sprint7_wheel_tests.json) `tests.unit.test_s7_kdf.HierarchyTests.test_separate_keys_integrate_with_unchanged_etm` |
| S7-IO-1 | Must | Password argument, UTF8 without normalization, diagnostics omit values | PASSED | [proof](verification/sprint7_wheel_tests.json) `tests.integration.test_s7_derive.DeriveCLITests.test_unicode_special_password_and_strict_uppercase_salt`; [proof](verification/sprint7_wheel_tests.json) `tests.integration.test_s7_derive.DeriveCLITests.test_invalid_arguments_and_no_password_echo` |
| S7-IO-2 | Must | Strict hex or existing CSPRNG 16-byte salt; explicit empty differs from omission | PASSED | [proof](verification/sprint7_wheel_tests.json) `tests.integration.test_s7_derive.DeriveCLITests.test_empty_password_and_explicit_empty_salt`; [proof](verification/sprint7_wheel_tests.json) `tests.integration.test_s7_derive.DeriveCLITests.test_real_1000_random_salts_and_automatic_cli_integration`; [proof](verification/sprint7_wheel_tests.json) `tests.integration.test_s7_derive.DeriveCLITests.test_invalid_arguments_and_no_password_echo` |
| S7-IO-3 | Must | Raw key only, no salt/header; failure preserves output | PASSED | [proof](verification/sprint7_wheel_tests.json) `tests.integration.test_s7_derive.DeriveCLITests.test_binary_output_only_key_and_stdout_retained`; [proof](verification/sprint7_wheel_tests.json) `tests.integration.test_s7_derive.DeriveCLITests.test_filesystem_failures_preserve_existing_data_and_no_success_stdout`; [proof](verification/sprint7_wheel_tests.json) `tests.integration.test_s7_derive.DeriveCLITests.test_injected_write_sync_replace_failures_and_cleanup` |
| S7-IO-4 | Should | Best-effort local-reference release and mutable-buffer wipe; Python limits documented | PASSED | [proof](verification/sprint7_wheel_tests.json) `tests.unit.test_s7_kdf.PBKDF2Tests.test_mutable_work_buffer_wiped_on_success_and_failure`; [proof](verification/sprint7_wheel_tests.json) `tests.integration.test_s7_derive.DeriveCLITests.test_secret_reference_release_and_operational_failures` |
| S7-TEST-1 | Must | Both complete RFC7914 section11 SHA256 vectors under approved C19, not RFC6070 SHA1 | PASSED | [proof](verification/sprint7_wheel_tests.json) `tests.unit.test_s7_kdf.PBKDF2Tests.test_rfc7914_both_complete_vectors` |
| S7-TEST-2 | Must | Repeated equal inputs produce identical bytes and match independent oracle | PASSED | [proof](verification/sprint7_wheel_tests.json) `tests.unit.test_s7_kdf.PBKDF2Tests.test_determinism_and_full_iteration_xor` |
| S7-TEST-3 | Must | Every requested length from 1 through 100 independently checked | PASSED | [proof](verification/sprint7_wheel_tests.json) `tests.unit.test_s7_kdf.PBKDF2Tests.test_all_lengths_1_through_100_and_block_boundaries` |
| S7-TEST-4 | Must | Actual installed OpenSSL kdf SHA256, explicit hex inputs, byte comparison | PASSED | [proof](verification/sprint7_wheel_tests.json) `tests.integration.test_s7_openssl.OpenSSLKDFTests.test_real_openssl_binary_pbkdf2_sha256` |
| S7-TEST-5 | Must | Deterministic hierarchy and independent HMAC references | PASSED | [proof](verification/sprint7_wheel_tests.json) `tests.unit.test_s7_kdf.HierarchyTests.test_reference_multiblock_counter_and_lengths` |
| S7-TEST-6 | Must | Distinct fixed purpose/Unicode contexts; same-context prefix property explicit | PASSED | [proof](verification/sprint7_wheel_tests.json) `tests.unit.test_s7_kdf.HierarchyTests.test_context_separation_and_same_context_prefix_property` |
| S7-TEST-7 | Must | 1000 real random 16-byte salts with no duplicates plus actual derive integration | PASSED | [proof](verification/sprint7_wheel_tests.json) `tests.integration.test_s7_derive.DeriveCLITests.test_real_1000_random_salts_and_automatic_cli_integration` |
| S7-TEST-8 | Should | Actual measured 10k/100k/1M, dkLen32, time/peak RAM/platform and independent comparison | PASSED | [proof](verification/sprint7_wheel_tests.json) `tests.integration.test_s7_evidence.Sprint7EvidenceTests.test_real_10k_100k_1m_measurements_match_current_kdf` |
| S7-CLI-5 | Could | Intentionally deferred by user; no password file/environment flags | NOT_VERIFIED | [proof](SPRINT7_CONTRACTS.md) |

## Changed and new files (legacy 60 untracked excluded)

- `ARCHITECTURE.md`
- `IMPLEMENTATION_PLAN.md`
- `KDF.md`
- `PROGRESS_CHECKPOINT.md`
- `README.md`
- `REQUIREMENTS_CONFLICTS.md`
- `REQUIREMENTS_MATRIX.md`
- `SPRINT7_CONTRACTS.md`
- `SPRINT7_REPORT.md`
- `STAGE3_PROGRESS.md`
- `TESTING.md`
- `pyproject.toml`
- `src/cryptocore/__init__.py`
- `src/cryptocore/cli.py`
- `src/cryptocore/derive.py`
- `src/cryptocore/kdf/__init__.py`
- `src/cryptocore/kdf/_common.py`
- `src/cryptocore/kdf/hierarchy.py`
- `src/cryptocore/kdf/pbkdf2.py`
- `src/cryptocore/kdf_io.py`
- `tests/integration/test_s5_evidence.py`
- `tests/integration/test_s6_evidence.py`
- `tests/integration/test_s7_derive.py`
- `tests/integration/test_s7_evidence.py`
- `tests/integration/test_s7_openssl.py`
- `tests/integration/test_stage1_audit.py`
- `tests/unit/test_s7_kdf.py`
- `tests/vectors/rfc7914_pbkdf2_sha256.json`
- `tools/audit_sprint7.py`
- `tools/benchmark_kdf.py`
- `tools/benchmark_kdf_lengths.py`
- `tools/prepare_kdf_vectors.py`
- `tools/verify_sprint7_wheel.py`
- `verification/sprint7_baseline.json`
- `verification/sprint7_benchmark_1000.json`
- `verification/sprint7_benchmark_10000.json`
- `verification/sprint7_benchmark_100000.json`
- `verification/sprint7_benchmark_1000000.json`
- `verification/sprint7_benchmark_final_20261130_1000.json`
- `verification/sprint7_benchmark_final_20261130_10000.json`
- `verification/sprint7_benchmark_final_20261130_100000.json`
- `verification/sprint7_benchmark_final_20261130_1000000.json`
- `verification/sprint7_benchmark_final_20261130_protocol.json`
- `verification/sprint7_benchmark_final_20261130_summary.json`
- `verification/sprint7_benchmark_lengths.json`
- `verification/sprint7_benchmark_protocol.json`
- `verification/sprint7_benchmark_summary.json`
- `verification/sprint7_final_review.json`
- `verification/sprint7_functional.json`
- `verification/sprint7_functional.log`
- `verification/sprint7_hardware.json`
- `verification/sprint7_packaging.json`
- `verification/sprint7_recovery_20261130.json`
- `verification/sprint7_requirements.json`
- `verification/sprint7_vectors.json`
- `verification/sprint7_wheel_tests.json`
- `verification/sprint7_wheel_tests.log`
