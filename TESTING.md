# Текущая проверка CryptoCore — Спринт 7

## Контрольная приёмка после паузы — 2026-12-09

Свежая полная регрессия нового установленного wheel1.0.0: **168 PASSED, 0 FAILED, 0 ERROR, 0 SKIPPED; 419.146063 с**. Покрытие: **1237/1239 строк = 99.83857950%; 350/352 ветвей = 99.43181818%**, все35 рабочих модулей, исключённых строк0. Подтверждены172/172 Must,20/20 Should,1/7 Could по C18/C19/C25. Криптографические алгоритмы не менялись.

Первый свежий прогон показал165 PASSED/3 FAILED: все три отказа относились к историческому SHA verification/README.md. Оригинальный файл восстановлен побайтово, актуальное руководство сохранено как verification/RELEASE_V1_GUIDE.md; тесты не ослаблялись. После трёх успешных целевых проверок выполнен этот полный повтор. Предыдущий неуспешный протокол сохранён.

63 расхождения CRLF/LF исправлены на уровне Git index и .gitattributes без изменения измеренных рабочих байтов. Две независимые сборки из выгрузок index дали одинаковый SHA256: `7bcadec1021ce80db4f90a0ad6fe746d7e4b482252aad02f7f63630d5fd2fc23`. Содержимое всех файлов wheel совпадает с принятой сборкой1.0.0 от30 ноября; отличается упаковочный ZIP timestamp. Оригинальные журналы/суммы сохранены.

Актуальные [тесты](verification/sprint8_tests_resume_20261209_final.json), [покрытие](verification/sprint8_coverage_resume_20261209_final.json), [воспроизводимые сборки](verification/release_v1_repro_20261209b.json), [план и примечания релиза](RELEASE_NOTES_v1.0.0.md). Всё ниже — датированные предыдущие состояния, не новые запуски9 декабря.

## Релиз1.0.0 — актуальная проверка

Новая полная регрессия установленного wheel1.0.0: **168 PASSED,0 FAILED,0 ERROR,0 SKIPPED за 762.363776с**. Покрытие всех35 рабочих модулей: **строки 1237/1239=99.83857950%; ветви 350/352=99.43181818%**, исключённых строк0. Все166 прежних test IDs сохранены; добавлены два теста версии и обезличивания. Подтверждены172/172 Must,20/20 Should,1/7 Could по согласованным C18/C19/C25.

[Релиз и фактические команды](RELEASE_V1_REPORT.md), [новый журнал](verification/sprint8_tests_release_v1.json), [новое покрытие](verification/sprint8_coverage_release_v1.json), [приёмка1.0.0](verification/release_v1_acceptance.json), [каждое требование](verification/release_v1_requirements.json), [происхождение доказательств](PRIVACY_PROVENANCE.md).

Ниже сохранены результаты и описания предрелизного С8/0.3.0. Его166 тестов и старые показатели не выдаются за новый запуск1.0.0. Исторические измерения не исправляются задним числом; raw-оригиналы и их SHA сохранены вне Git, публикационные копии имеют отдельные SHA. Длительные STS/гигабайтные SHA/1M PBKDF2 не повторялись: проверены сохранённые результаты и неизменённые вычислительные зависимости.

## Финальная актуализация С8 — 2026-11-30

С1–С8 завершены по согласованным контрактам: **172/172 Must,20/20 Should,1/7 Could PASSED**. С8:24/24 Must,6/6 Should. Новая полная регрессия отдельно установленного wheel: **166 PASSED, 0 FAILED, 0 ERROR, 0 SKIPPED; 404.497299 с**. C25: строки **1237/1239 = 99.83857950%**, ветви **350/352 = 99.43181818%**; все35 рабочих модулей, CLI/IO/private kernels включены, исключённых строк0. Это не покрытие всех возможных путей. [Финальная приёмка](FINAL_ACCEPTANCE_REPORT.md), [тесты](FINAL_TEST_REPORT.md), [реестр199](verification/sprint8_all_requirements.json). С18/C19/C25 остаются явными техническими уточнениями, а не исправлением оригинального ТЗ. Коммит/push С8 не выполнялись. Нижеследующие датированные сведения — история; они не отменяют текущий результат.

Один фактически работающий запуск всего набора (выберите свободное имя):

```powershell
.\.venv\Scripts\python.exe -B tests/run_tests.py --report verification/local_final_repeat_1.json
```

Финальная покрытая регрессия выполнена из wheel, а не из src. Точный протокол: verification/sprint8_packaging.json. Было последовательно выполнено:

```powershell
.\.venv\Scripts\python.exe -B tools/verify_sprint8_wheel.py --prepare --run-id final2
.\.venv\Scripts\python.exe -B tools/verify_sprint8_wheel.py --finish --run-id final2 --coverage-run-id final
```

Эти имена уже заняты: для повтора выберите новые run-id/coverage-run-id. HTML/XML/JSON и process snapshots — artifacts/sprint8/coverage/final. Политика знаменателя, инструменты и ограничения: docs/DEVELOPMENT.md. tools/audit_final.py проводит финальную сверку без повторения тяжёлых вычислений; также требует свободный --run-id для нового отчёта. Прошлые STS/GiB/1M не переименованы в новые запуски. Полный аудит свежей копии требует отдельного архива исторических результатов и внешних утилит; обычный wheel от них не зависит.


## Исторические протоколы С1–С7

Итог: **22/22 Must, 3/3 Should; 151 PASSED / 0 FAILED / 0 ERROR / 0 SKIPPED**, 514.457 с из установленного wheel0.3.0. Накопленно148/172 Must,14/20 Should; Could источника пароля отложен. Все прежние126 тестов прошли, технических блокеров нет. C19 явно согласован пользователем и подлежит учёту при преподавательской приёмке.

2026-11-30. Реализация ограничена С7. Итоговые числа и статусы: [SPRINT7_REPORT.md](SPRINT7_REPORT.md), [реестр каждого требования](verification/sprint7_requirements.json), [полная регрессия wheel](verification/sprint7_wheel_tests.json), [пакет](verification/sprint7_packaging.json). Рабочие уточнения отделены от оригинального m7 в [SPRINT7_CONTRACTS.md](SPRINT7_CONTRACTS.md); C19 означает оба SHA256-вектора RFC7914 §11, не SHA1 из RFC6070. API/безопасность/проверенные команды: [KDF.md](KDF.md).

Быстрая относительно прежних тяжёлых экспериментов регрессия; выберите свободное имя отчёта:

```powershell
.\.venv\Scripts\python.exe -B tests/run_tests.py --report verification/sprint7_repeat.json
.\.venv\Scripts\python.exe -B tests/run_tests.py --pattern 'test_s7*.py' --report verification/sprint7_functional_repeat.json
```

Полная регрессия включает оба RFC7914-вектора целиком (c1 и c80000, dk64), все прежние126 test IDs, NIST AES/SHA/GCM KAT и RFC4231, реальный OpenSSL, 1000 генераций salt и отдельные реальные вызовы derive с автоматическим salt. Негативные тесты проверяют отклонение c>1M до PRF, строгий hex, файловые ошибки, неполную запись, fsync/replace, сохранность output и отсутствие секрета в диагностике. Старые STS, гигабайтные SHA и GCM/HMAC ресурсные прогоны проверяются по сохранённым доказательствам и SHA зависимостей, без повторения тяжёлых расчётов. Эти исторические доказательства не выдаются за новые запуски.

Исходная сборка/изолированная установка и полная регрессия выполнены `tools/verify_sprint7_wheel.py`; скрипт сознательно откажется перезаписывать уже существующие каталоги/отчёты. Для повторной проверки wheel используйте новые пути (manual_repeat_1 должен отсутствовать):

```powershell
.\.venv\Scripts\python.exe -m pip wheel --no-build-isolation --no-deps . --wheel-dir artifacts/sprint7/manual_repeat_1/wheels
.\.venv\Scripts\python.exe -m venv artifacts/sprint7/manual_repeat_1/venv
.\artifacts\sprint7\manual_repeat_1\venv\Scripts\python.exe -m pip install --no-index --no-deps artifacts/stage1_audit/wheels/pycryptodome-4.3.0-cp39-abi3-win_amd64.whl artifacts/sprint7/manual_repeat_1/wheels/cryptocore-0.3.0-py3-none-any.whl
.\artifacts\sprint7\manual_repeat_1\venv\Scripts\python.exe -m pip check
.\artifacts\sprint7\manual_repeat_1\venv\Scripts\cryptocore.exe derive --password passwd --salt 73616c74 --iterations 1 --length 64
.\artifacts\sprint7\manual_repeat_1\venv\Scripts\python.exe -B tests/run_tests.py --report verification/sprint7_wheel_repeat_1.json
```

Фактически использованные команды и пути первоначальной отдельной установки сохранены в packaging JSON; они проверены на Windows. sys.path тестового runner добавляет корень tests, не src; API smoke проверяет расположение пакета в site-packages, совпадение metadata/__version__, и каждый из35 .py wheel сравнивается с исходником. Внешний OpenSSL находится через tests.support.openssl_path; version и kdf -help, все hexpass/hexsalt/iter/keylen/digest/-binary команды и результаты находятся в metrics.s7_openssl. Пароли в этих отчётах — только публичные тестовые фикстуры. Default provider + pkcs5:1 — локальный профиль коротких KAT, глобальные настройки не меняются.

Производительность: [окончательная сводка](verification/sprint7_benchmark_final_20261130_summary.json), три отдельных JSON с фактическим временем/пиком памяти/параметрами/хешами KDF и hashlib-сравнением. 10k,100k,1M имеют dkLen32; дополнительный [замер длин16/33/64](verification/sprint7_benchmark_lengths.json) при10k показывает стоимость выходных блоков. [Оборудование](verification/sprint7_hardware.json). Старые результаты25 ноября сохранены отдельно. Без выдуманного SLA; диапазон c=1…1M/default100k — согласованное решение пользователя, 2M не вычисляется.

Только при технической необходимости повторить измерения, последовательно, со свободным run-id:

```powershell
.\.venv\Scripts\python.exe -B tools/benchmark_kdf.py --pilot --run-id repeat_1
.\.venv\Scripts\python.exe -B tools/benchmark_kdf.py --full --run-id repeat_1
```

Pilot содержит предварительную оценку, а полные JSON — фактические результаты, не экстраполяцию. Каждый процесс выполняет собственный PBKDF2/HMAC/SHA256; память измеряется Windows API, удержание от сна освобождается в finally. Нельзя менять код KDF во время опыта. Файл artifacts/sprint7/benchmark/repeat_1/STOP прерывает новый замер, сохраняя его как INTERRUPTED, а не PASSED. Уже завершённые результаты не перезаписываются. Память зависит от password/salt/dkLen; отсутствие истории U не означает постоянный расход при произвольном размере всех входов.

Приёмка: `tools/audit_sprint7.py` проверяет конкретные реально прошедшие test IDs, wheel, актуальность source SHA и дополнительные замеры; оригинальные ID/приоритеты сохраняются. Точное соответствие каждого пункта и оговорки C19 представлены в SPRINT7_REPORT.md. Could S7-CLI-5 отложен. С8 не запускается.

---

# Историческая проверка — Спринт 6 (сохранено)

Актуализировано 2026-11-25. С6: **27/27 Must, 1/1 Should PASSED по уточнениям пользователя**. По проекту **126/172 Must, 11/20 Should**. Новая финальная регрессия из отдельного wheel: **126 PASSED / 0 FAILED / 0 ERROR / 0 SKIPPED**, 197.816 с; все прежние104 test IDs прошли. С7–С8 не начаты.

[Все28 требований](SPRINT6_REPORT.md), [реестр](verification/sprint6_requirements.json), [запуск](verification/sprint6_wheel_tests.json), [wheel](verification/sprint6_packaging.json), [уточнения](SPRINT6_CONTRACTS.md). C18 расширяет исходную формулу, буквальный MAC(C||AAD) не заявляется. Первый полный запуск с историческим запретом С6 сохранён: verification/sprint6_regression.json (125 PASSED,1 FAILED); после исправления выполнена новая полная регрессия.

Одна команда обычной полной регрессии; имя отчёта должно быть свободно:

```powershell
.\.venv\Scripts\python.exe tests/run_tests.py --report verification/sprint6_repeat.json
```

Новые тесты: test_s6_gcm.py, test_s6_etm.py, test_s6_cli_io.py, test_s6_evidence.py. 2250 официальных CAVP AES128/tag128, включая590 ожидаемых отказов;60 API EVP случаев в обоих направлениях и12 CLI-сочетаний;1000 nonce, подмена и файловые ошибки. Происхождение fixtures: tests/vectors/nist_gcm_sources.json. Сохранённые fixtures повторно не скачиваются и не заменяются.

Новый настоящий AAD100663297 байт прочитан в обеих фазах под Windows Job limit67108864:21.532093 с, peak working set25120768,private commit16457728 байт;1537 чтений по65536 максимум на фазу. Тег dc030787e28762f762301e55fab4782a совпал с EVP. Это API-тест, не огромный --aad argv. [Пилот](verification/sprint6_memory_pilot.json), [предварительный план](verification/sprint6_memory_protocol.json), [полный результат](verification/sprint6_memory_full.json), [benchmark](verification/sprint6_benchmark.json).

Для диагностического повторения используйте отдельную копию с незанятыми S6 resource/work путями, сохранив оригинальные доказательства:

```powershell
.\.venv\Scripts\python.exe tools/verify_gcm_memory.py --pilot
# Изучить verification/sprint6_memory_protocol.json: прогноз, лимиты, диск.
.\.venv\Scripts\python.exe tools/verify_gcm_memory.py --full
```

Скрипт отказывается перезаписывать результаты. STOP-файл artifacts/sprint6/memory/STOP или Ctrl+C прерывает worker с INTERRUPTED, не PASSED. Запрос предотвращения сна временный. Обычная регрессия проверяет сохранённое resource evidence без повторения большого прогона.

Независимый адаптер tests/openssl_evp.py использует реальную OpenSSL3.x DLL, по умолчанию C:/Program Files/Git/mingw64/bin/libcrypto-3-x64.dll. Для другой существующей DLL задайте абсолютный CRYPTOCORE_LIBCRYPTO только в процессе запуска. PATH/системная установка не нужны. Нерабочий EVP даёт ошибку, не skip; openssl enc -aes-128-gcm не применяется.

Первую отдельную сборку выполняет tools/verify_sprint6_wheel.py: новый venv, offline PyCryptodome wheel, pip check,29 совпавших source files,15 GCM API и1 EtM API smoke,CLI и полная126-регрессия. Установленный Python: artifacts/sprint6/packaging/venv/Scripts/python.exe. Повтор в занятых путях запрещён; нужна отдельная копия, не удаление оригиналов.

На другой машине для полного набора нужны также прежние внешние инструменты и доказательства из исторических инструкций ниже; отсутствие не закрывает Must. STS, большие SHA/HMAC при С6 не повторялись, их ядро сохранено побайтово.

---

# Исторические протоколы С1–С5 (сохранены ниже)

# Проверки CryptoCore и официальный NIST STS

Дата актуализации: 2026-11-20. **С1–С5: 99/99 Must PASSED; С5: 21/21. Спринт 6 не начат.**

## Проверки Спринта 5

Фактическая итоговая регрессия С1–С5 из отдельно установленного wheel: **104 PASSED / 0 FAILED / 0 ERROR / 0 SKIPPED**, 138.297 с. [Регрессия](verification/sprint5_wheel_tests.json), [лог](verification/sprint5_wheel_tests.log), [wheel](verification/sprint5_packaging.json), [все Must](verification/sprint5_requirements.json), [отчёт](SPRINT5_REPORT.md). Все прежние 85 тестов пройдены снова. Прежние STS и гигабайтные SHA-прогоны не повторялись.

Обычное повторение (выберите ещё не существующее имя отчёта):

```powershell
.\.venv\Scripts\python.exe tests/run_tests.py --report verification/local_sprint5.json
.\.venv\Scripts\python.exe tests/run_tests.py --pattern test_s5*.py --report verification/local_sprint5_only.json
.\.venv\Scripts\python.exe tools/audit_sprint5.py --output verification/local_sprint5_audit.json
```

Последняя команда проверяет сохранённую финальную регрессию и evidence; это не новый запуск тестов. Runner отказывается перезаписывать существующие JSON/логи. Исходные RFC-векторы получены непосредственно с RFC Editor: [fixture, URL, SHA-256, разделы](tests/vectors/rfc4231_hmac_sha256.json). tools/prepare_hmac_vectors.py извлекает все семь случаев в новый --output. Случай 5 сравнивает только опубликованный 128-битный префикс, прочие — полные теги. Никакая проверка не подменяет ожидаемое значение вычислением собственной HMAC.

Независимые тесты используют стандартный hmac только как oracle. Проверены 154 сочетания ключа/сообщения, 80 разбиений, API пустого ключа/сообщения, copy/digest/update, вызов compare_digest, 12 CLI сочетаний, 16 ошибок аргументов, подмена одного бита, неверный ключ и повреждённый MAC. Частичные ошибки чтения/fsync/replace и алиасы сохраняют данные. PowerShell-примеры README фактически выполнены: [запуск](verification/sprint5_readme_examples.json).

Отдельный реальный HMAC-файл **100 663 297 байт** обработан за **198.853 с**, working set **22.672 МиБ**, private commit **14.492 МиБ**. Windows Job Object ограничил доступную **процессу** committed memory 64 МиБ до чтения; попытка выделить 128 МиБ отклонена. Это не утверждение о превышении всей физической RAM компьютера. Пилот 1 МиБ и предварительная оценка времени сохранены; результат полностью совпал с независимым hmac. [Пилот](verification/sprint5_memory_pilot.json), [протокол](verification/sprint5_memory_protocol.json), [полный прогон](verification/sprint5_memory.json).

Фактически исполненные команды подготовки/приёмки (результаты уже существуют, повторно в этом workspace не запускать):

```powershell
.\.venv\Scripts\python.exe tools/verify_hmac_memory.py --pilot
.\.venv\Scripts\python.exe tools/verify_hmac_memory.py --full
.\.venv\Scripts\python.exe tools/verify_stage2_wheel.py --phase sprint5 --full-tests
.\.venv\Scripts\python.exe tools/audit_sprint5.py
```

Для нового эксперимента нужна отдельная копия проекта/набор результатов; инструменты сохраняют прежние файлы и отказываются их перезаписывать. Данные, wheel, venv и логи worker находятся внутри artifacts/. При явном запросе остановки файл artifacts/sprint5_20261120/memory/STOP или Ctrl+C прерывает worker, оставляя статус INTERRUPTED, а не PASSED. Временный запрос предотвращения сна снят; постоянные настройки Windows не менялись.

## Проверки Спринта 4

```powershell
.\.venv\Scripts\python.exe tools/verify_stage2_wheel.py --phase sprint4_final --full-tests
.\.venv\Scripts\python.exe tools/audit_sprint4.py
```

Исторический функциональный запуск 9 ноября после исправления адаптера Windows `sha256sum`: **78 PASSED, 0 FAILED, 0 ERROR, 0 SKIPPED**, 122.614 с. Сам по себе он ещё не доказывал завершение тяжёлых проверок. [JSON](verification/sprint4_functional.json), [лог](verification/sprint4_functional.log). Первоначальная ошибка теста сохранена в `artifacts/stage2/sprint4_failed_adapter.*`; проверяемые алгоритмы не менялись из-за неё. Windows GNU `sha256sum` добавляет маркер `*` для бинарного ввода: сравниваются hex-значения, а точный формат CryptoCore с двумя пробелами проверяется отдельно.

Команды итоговой проверки выше фактически выполнены 16 ноября после получения обоих полных результатов: **85 PASSED, 0 FAILED, 0 ERROR, 0 SKIPPED**, 135,290 с. Wheel установлен отдельно и проверен вместе с CLI. [Регрессия](verification/sprint4_final_wheel_tests.json), [wheel](verification/sprint4_final_packaging.json), [реестр 21 Must](verification/sprint4_requirements.json). Уже существующие отчёты/окружения защищены от перезаписи; повторять их без причины не нужно. Текущий статус — в [PROGRESS_CHECKPOINT.md](PROGRESS_CHECKPOINT.md).

Обычная повторная регрессия проверяет готовые доказательства больших прогонов, не запускает их снова:

```powershell
.\.venv\Scripts\python.exe tests/run_tests.py --report verification/local_s4.json
```

Оригинальные byte-oriented NIST CAVP-векторы ShortMsg/LongMsg/Monte Carlo: [источники, исходные имена и SHA-256](tests/vectors/nist/SOURCES.json). Все предоставленные случаи обоих выбранных алгоритмов запускаются; битовые сообщения, не кратные байту, вне контракта `update(bytes)`. Monte Carlo: 100 внешних × 1000 внутренних итераций на алгоритм. Независимый эталон в тестах — `hashlib`; производственный код его не импортирует.

S4-TEST-3 подтверждён 2026-11-12 реальными `sha256sum`, оригинальным `sha3sum -a 256` 1.05 и дополнительным OpenSSL. Разрешённый portable Strawberry Perl 5.42.3.1 находится в `artifacts/sprint4_completion_20261112/sha3sum/`. [Официальный SHA-256 и состав извлечения](verification/sprint4_sha3sum_toolchain.json), [версии, команды, stdout/stderr](verification/sprint4_system_compatibility_final.json). На native Windows обе sum-утилиты добавляют binary-маркер `*`; сравниваются digest, а явные text-режимы на LF-безопасных данных отдельно подтверждают два пробела и путь. Для бинарных CR/LF применяется `-b`. Переводы stdout CRLF нормализуются к LF. Locale `C` задаётся только дочерним процессам, PATH не меняется. Первый неудачный отчёт проверки формата сохранён отдельно; алгоритмы не менялись.

Воспроизводимое получение разрешённого инструмента без системной установки:

```powershell
.\.venv\Scripts\python.exe tools/bootstrap_sha3sum.py
.\.venv\Scripts\python.exe tools/verify_hash_commands.py --report verification/local_system_compatibility.json --work-dir artifacts/local_system_compatibility
```

Профилирование и измерения до/после оптимизации: `verification/stage2_sha256_{before,after}.json`, `stage2_sha3_{before,after}.json`; исходные профили — `artifacts/stage2/` и `verification/*.profile.txt`. Оптимизация разворачивает фиксированные операции раундов в обычный Python; воспроизводимый генератор — `tools/generate_hash_kernels.py`. Все NIST KAT и регрессия после неё выполнены заново. JIT измерен отдельно, тяжёлый прогон использует обычный Python без JIT.

Сохранённые независимые замеры **12 ноября** на 20 МиБ: SHA3-256 65,8425 с, SHA-256 84,8448 с; [протокол, скорости, оценка времени, пилот и RAM](verification/sprint4_completion_protocol.json). Это исторические оценки, не новое измерение 16 ноября. Общий файл подготовлен потоково один раз. Ниже команды фактически принятых полных прогонов: SHA3 выполнен 12 ноября, SHA-256 завершён после восстановления 16 ноября. **Оба уже PASSED и повторно не запускались.**

```powershell
.\.venv\Scripts\python.exe tools/verify_large_files.py --bytes 1000000001 --algorithms sha3-256 --work-dir artifacts/sprint4_completion_20261112/large --metadata verification/sprint4_minimal_input.json --execution-report verification/sprint4_sha3_large_execution.json --benchmark-report verification/sprint4_resume_sha3_20mib.json --stop-file artifacts/sprint4_completion_20261112/STOP
.\.venv\Scripts\python.exe tools/verify_large_files.py --bytes 1000000001 --algorithms sha256 --work-dir artifacts/sprint4_completion_20261112/large --metadata verification/sprint4_minimal_input.json --execution-report verification/sprint4_sha256_large_execution_resume2.json --benchmark-report verification/sprint4_resume_sha256_20mib.json --stop-file artifacts/sprint4_completion_20261112/STOP
```

Размер **1 000 000 001 байт**: минимальное целое число байт строго больше **1 ГБ = 10^9 байт**, как указано в m4; ГиБ в исходном требовании не указан. [Metadata и эталонные SHA-256/SHA3-256](verification/sprint4_minimal_input.json). Старый файл 1 073 741 825 байт и прерванные результаты не изменялись. Каждый worker получает Windows Job Object с лимитом committed process memory **96 МиБ** до чтения данных; попытка выделить 192 МиБ обязана завершиться `MemoryError`. Это проверка размера больше **доступной процессу памяти**, а не всей физической RAM ноутбука. Чтение — 65536 байт; peak working set измеряется PSAPI, private commit — Job Object. Временный `SetThreadExecutionState` предотвращает автоматический сон и затем снимается; постоянные настройки Windows не меняются. Явный сон/закрытие крышки этим API не блокируются.

Оба полных последовательных прогона **PASSED**: SHA3-256 3067.803 с, SHA-256 1690.534 с. Новая полная регрессия из установленного wheel: **85 PASSED, 0 FAILED/ERROR/SKIPPED**. [Отчёт и память](SPRINT4_REPORT.md), [регрессия](verification/sprint4_final_wheel_tests.json). Завершённые JSON связывают результат с SHA-256 исходных модулей; регрессия проверяет их актуальность без повторного многочасового чтения. Скрипт отказывается автоматически перезаписывать завершённые результаты. Повторять тяжёлую проверку следует в отдельной копии workspace или после явного архивирования её собственных результатов; старые проверки Этапа 1 не затрагиваются.

## Историческая регрессия Спринтов 1–3

```powershell
.\.venv\Scripts\python.exe tests/run_tests.py --report verification/local.json
```

Запуск от 2026-11-09: **62 PASSED, 0 FAILED, 0 ERROR, 0 SKIPPED**, 86.109 с. [JSON](verification/nist_sts_regression.json), [лог](verification/nist_sts_regression.log). Он сохранён как историческое доказательство, не выдаётся за новый прогон. Код 0 — полный успех; 1 — failures/errors; 2 — обязательная внешняя проверка пропущена. OpenSSL используется реальным subprocess; путь задаётся OPENSSL_EXE или определяется через PATH/Git for Windows.

Набор проверяет AES KAT, собственные пять режимов, PKCS#7, бинарный полный цикл, CLI, OpenSSL в обоих направлениях, RNG, атомарность файлов и память. tracemalloc измеряет Python-аллокации, не полный RSS. `NISTSTSAvailabilityTests.test_official_nist_sts_all_15` теперь валидирует реальные результаты STS и их происхождение: это не имитация статистических тестов и не новый запуск STS при каждом unittest.

## S3-TEST-3 — PASSED

Все **15 тестов, 188 подтестов** выполнены официальным STS. Выборка: 100 000 000 байт, 800 × 1 000 000 бит, binary MSB-first. SHA-256: `5faab330d7ba576a3fcd6dc67d6f86ba0bbe1c8b4cd25a3dd2bcfcd62ff91c6e`. Источник — функция CSPRNG проекта, без изменения алгоритмов.

Основной прогон четырьмя процессами: 306.343 с; пилот 1.398 с, контроль data.e 1.356 с. Windows sleep guard был успешно установлен и снят. Все пропорции и P_T прошли; у Excursions/Variant 496 применимых потоков и 304 неприменимых, не засчитанных успешными. Отдельные p<0.01 сохранены и интерпретированы по NIST.

- [Полный отчёт, параметры, ограничения и команды повторения](NIST_STS_REPORT.md).
- [Предварительно зафиксированный протокол](verification/nist_sts_protocol.json).
- [Все p-values/маски применимости и статусы](verification/nist_sts_results.json).
- [188 отдельных сводок](verification/nist_sts_subtests.csv).
- [Сырые отчёты/диалоги/логи](verification/nist_sts_raw_reports.zip).
- [Объединённый штатный отчёт NIST](verification/nist_sts_finalAnalysisReport.txt).
- [Сверка официального Zig](verification/nist_sts_toolchain.json), [сборка оригинального STS](verification/nist_sts_build.json), [калибровка](verification/nist_sts_calibration.json), [время и ресурсы](verification/nist_sts_execution.json).

Фактически использован один уже сохранённый файл `artifacts/nist_sts_20261109/random.bin`; данные не подбирались повторно. Новая генерация допускается только как отдельный заранее спланированный эксперимент с отдельными путями/metadata, а не ради улучшения результата. Для воспроизведения текущих чисел нужен сохранённый бинарный файл с указанным хешем.

## Сборка и повторение STS

Компилятор, оригинальные исходники, exe, кэши и скрипты находятся внутри `artifacts/`; его нужно переносить отдельно от Git. Системный PATH, реестр, WSL и глобальные пакеты не менялись. Официальный C-код собрался без патчей. Штатные функции NIST используются и для объединения результатов; Python только управляет запуском и проверяет/суммирует реальные выходные файлы.

Скрипты bootstrap.py, build.py, run.py pilot/calibration/full, build_aggregate.py и analyze.py и порядок действий описаны в [разделе 10 отчёта](NIST_STS_REPORT.md#10-повторный-запуск). Они не перезаписывают существующие каталоги запусков. Перед повторением архивировать старые результаты и сохранить random.bin. analyze.py требует ручного обзора перед сменой итогового статуса. Случайность статистическими тестами не сертифицируется.

## Исторические данные

`verification/nist_availability.json`, `nist_data.json`, `stage1_nist_recheck.json`, sprint1/sprint2/sprint3 и stage1_final относятся к проверкам 2026-11-06; их BLOCKED/SKIPPED отражают тогдашнюю среду. Это не текущий статус. Старые выборки 12 500 000 байт не изменялись.

Smoke-проверки 1000 ключей/IV и веса Хэмминга остаются отдельными тестами и не заменяют официальный STS. Для случайных p-values и уникальности результат каждого запуска фиксируется в JSON регрессии.
