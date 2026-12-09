# Отчёт Спринта8 CryptoCore

## Контрольная приёмка после паузы — 2026-12-09

Свежая полная регрессия нового установленного wheel1.0.0: **168 PASSED, 0 FAILED, 0 ERROR, 0 SKIPPED; 419.146063 с**. Покрытие: **1237/1239 строк = 99.83857950%; 350/352 ветвей = 99.43181818%**, все35 рабочих модулей, исключённых строк0. Подтверждены172/172 Must,20/20 Should,1/7 Could по C18/C19/C25. Криптографические алгоритмы не менялись.

Первый свежий прогон показал165 PASSED/3 FAILED: все три отказа относились к историческому SHA verification/README.md. Оригинальный файл восстановлен побайтово, актуальное руководство сохранено как verification/RELEASE_V1_GUIDE.md; тесты не ослаблялись. После трёх успешных целевых проверок выполнен этот полный повтор. Предыдущий неуспешный протокол сохранён.

63 расхождения CRLF/LF исправлены на уровне Git index и .gitattributes без изменения измеренных рабочих байтов. Две независимые сборки из выгрузок index дали одинаковый SHA256: `7bcadec1021ce80db4f90a0ad6fe746d7e4b482252aad02f7f63630d5fd2fc23`. Содержимое всех файлов wheel совпадает с принятой сборкой1.0.0 от30 ноября; отличается упаковочный ZIP timestamp. Оригинальные журналы/суммы сохранены.

Актуальные [тесты](verification/sprint8_tests_resume_20261209_final.json), [покрытие](verification/sprint8_coverage_resume_20261209_final.json), [воспроизводимые сборки](verification/release_v1_repro_20261209b.json), [план и примечания релиза](RELEASE_NOTES_v1.0.0.md). Всё ниже — датированные предыдущие состояния, не новые запуски9 декабря.

## Релиз1.0.0 — актуальная проверка

Новая полная регрессия установленного wheel1.0.0: **168 PASSED,0 FAILED,0 ERROR,0 SKIPPED за 762.363776с**. Покрытие всех35 рабочих модулей: **строки 1237/1239=99.83857950%; ветви 350/352=99.43181818%**, исключённых строк0. Все166 прежних test IDs сохранены; добавлены два теста версии и обезличивания. Подтверждены172/172 Must,20/20 Should,1/7 Could по согласованным C18/C19/C25.

[Релиз и фактические команды](RELEASE_V1_REPORT.md), [новый журнал](verification/sprint8_tests_release_v1.json), [новое покрытие](verification/sprint8_coverage_release_v1.json), [приёмка1.0.0](verification/release_v1_acceptance.json), [каждое требование](verification/release_v1_requirements.json), [происхождение доказательств](PRIVACY_PROVENANCE.md).

Ниже сохранены результаты и описания предрелизного С8/0.3.0. Его166 тестов и старые показатели не выдаются за новый запуск1.0.0. Исторические измерения не исправляются задним числом; raw-оригиналы и их SHA сохранены вне Git, публикационные копии имеют отдельные SHA. Длительные STS/гигабайтные SHA/1M PBKDF2 не повторялись: проверены сохранённые результаты и неизменённые вычислительные зависимости.

2026-11-30 UTC. **24/24 Must,6/6 Should PASSED по согласованным контрактам**. Исходный m8 содержит ровно30 требований; не24 всего. Накопленно172/172 Must,20/20 Should,1/7 Could. Полная регрессия установленного wheel: **166 PASSED, 0 FAILED, 0 ERROR, 0 SKIPPED; 404.497299 с**. Покрытие: строки **1237/1239 = 99.83857950%**, ветви **350/352 = 99.43181818%**. Реестр с полным исходным содержанием,критериями,реализацией,test IDs и доказательствами: [С8](verification/sprint8_requirements.json),[все199](verification/sprint8_all_requirements.json),[матрица](REQUIREMENTS_MATRIX.md).

## Что изменено

Созданы API/USERGUIDE/DEVELOPMENT,Mermaid-граф,6 исполняемых API-примеров,реальная CLI-демонстрация,CHANGELOG/CONTRIBUTING/SECURITY,итоговые отчёты.15 новых содержательных тестов проверяют сквозные компоненты,ошибки IO/диагностики и защитные границы. Добавлены воспроизводимые coverage/wheel/benchmark/audit-средства. Исправлены только checked write старого AES workflow и sanitization CLI parser; алгоритмы/форматы не менялись. Три старых evidence-теста актуализированы только для этих несвязанных fingerprint-изменений; семантические границы проверены AST,все151 прежних test IDs прошли.

## Приёмка

- S8-STR-1…4:исходные требования/предыдущие результаты/структураtests сохранены;35 runtime-docstrings/APIинвентарь,docsсозданы.
- S8-TEST-1…8:unit/integration/negative/KAT/OpenSSL,одна команда,benchmark,память/очистка;6 Must/2 Should. C25 — отдельно>90% строк/ветвей всех модулей. Сохранённые STS/GiB/1M не названы новыми запусками.
- S8-DOC-1…5:все публичные модули/сигнатуры/типы/ограничения/результаты/ошибки/примеры/security/version/диаграмма;4 Must/1 Should. Необязательный CMAC явно отсутствует.
- S8-UG-1…7:Windows/PyCharm и инструкцииLinux/macOS,все реальные сценарии/AAD,ошибки/коды,практики/шпаргалка,OpenSSL/GPGсравнение;6 Must/1 Should. Непроверенные ОС не объявлены проверенными.
- S8-QA-1…6:внутренний аудит всех runtime-модулей,два найденных дефекта исправлены,лимиты/ресурсные доказательства проверены,версии зафиксированы,CHANGELOG/CONTRIBUTING/SECURITYготовы;4 Must/2 Should. ОграниченияPython/nonce/replay раскрыты.

Детальные фактические результаты/KAT/память/скорость/wheel/неуспешные предварительные опыты: [FINAL_TEST_REPORT.md](FINAL_TEST_REPORT.md). Все68 прежних untracked и старые verification побайтово сохранены; оригинальные9 документов требований не изменены. [Проверка](verification/sprint8_preservation.json). Изменённые/новые файлы перечислены в финальной приёмке и sprint8_git_state.json.

## Решения и ограничения

Полная приёмка относится к пользовательским C18/C19/C25 и сохранённым контрактам; это не заявление буквальной совместимости неоднозначных оригинальных примеров,сертификации или абсолютной безопасности. Преподавателю предъявляются исходное ТЗ и SPRINT6/7/8_CONTRACTS.md. Технических блокеров при принятии этих уточнений нет; невыбранные6 Could не блокируют Must. Дальнейшие спринты не начинаются. Коммит/push не выполнены; публикация — только после отдельной команды пользователя.

## Каждое требование С8

| Полный ID | Приоритет | Статус | Поведение и фактическое доказательство |
| :-- | :-- | :-- | :-- |
| S8-STR-1 | Must | PASSED | Сохранены предыдущие API/форматы/151 test IDs/исходные документы; старые доказательства проверены по SHA. [Доказательство](verification/sprint8_preservation.json) |
| S8-STR-2 | Must | PASSED | docs/API.md,USERGUIDE.md,DEVELOPMENT.md,examples/demo.py созданы; инвентарь проверен. [Доказательство](verification/sprint8_documentation.json) |
| S8-STR-3 | Must | PASSED | tests/unit,integration,vectors,run_tests.py сохранены; discovery исполнил166 методов. [Доказательство](verification/sprint8_tests_final.json) |
| S8-STR-4 | Must | PASSED | 35/35 рабочих модулей имеют docstring; полные контракты/комментарии API, стили новых файлов проверены. [Доказательство](verification/sprint8_api_inventory.json) |
| S8-TEST-1 | Must | PASSED | 1237/1239 строк,350/352 ветвей; все35 модулей,исключений0; C25 согласован. [Доказательство](verification/sprint8_coverage_final.json) |
| S8-TEST-2 | Must | PASSED | Официальные AES/GCM/SHA/HMAC KAT и оба полных RFC7914 SHA256-вектора выполнены; C19 явный. [Доказательство](verification/sprint8_tests_final.json) |
| S8-TEST-3 | Must | PASSED | Все6 режимовCLI,оба хеша,HMAC create/verify,derive→hierarchy→EtM и обнаружение подмены. [Доказательство](verification/sprint8_demo_final2.json) |
| S8-TEST-4 | Must | PASSED | Некорректные аргументы/ключи/IV/AAD/теги/FS/права/короткие записи; отказ без plaintext/потери output. [Доказательство](verification/sprint8_tests_final.json) |
| S8-TEST-5 | Should | PASSED | 18 фактических AES-пар/6 хеш-сравнений;10k/100k/1M из сохранённого реального С7,без SLA. [Доказательство](verification/sprint8_benchmark_final.json) |
| S8-TEST-6 | Must | PASSED | Новый настоящий OpenSSL enc/EVP/kdf,sha256sum,штатныйsha3sum; результаты/команды совпали. [Доказательство](verification/sprint8_tests_final.json) |
| S8-TEST-7 | Should | PASSED | Оба завершённых1000000001-байтных SHA/лимиты сохранены; mutable-очистка/refs и cleanup проверены,без гарантии стиранияimmutable. [Доказательство](verification/sprint8_security_audit.json) |
| S8-TEST-8 | Must | PASSED | Одна команда tests/run_tests.py запускает весь набор; фактический финальный запуск через wheel зафиксирован. [Доказательство](verification/sprint8_packaging.json) |
| S8-DOC-1 | Must | PASSED | Документированы все35 модулей и публичные классы/функции/реэкспорты. [Доказательство](docs/API.md) |
| S8-DOC-2 | Must | PASSED | Сигнатуры/типы/единицы/форматы/ограничения/результаты/ошибки/примеры/security;6 Python-примеров исполнены. [Доказательство](docs/API.md) |
| S8-DOC-3 | Must | PASSED | Структура по aes,modes/hash/mac/kdf/csprng и CLI/IO; GCM в настоящем modes.gcm,CMAC явно отсутствует. [Доказательство](docs/API.md) |
| S8-DOC-4 | Should | PASSED | Mermaid-граф реальных зависимостей CLI/IO/алгоритмов и готового AES-блока. [Доказательство](docs/API.md) |
| S8-DOC-5 | Must | PASSED | Версия0.3.0 совпадает с metadata; Python/Windows и ограничения платформ/API/форматов описаны. [Доказательство](verification/sprint8_packaging.json) |
| S8-UG-1 | Must | PASSED | Полные реально существующие CLI-флаги/форматы/default/exit codes/сценарии. [Доказательство](docs/USERGUIDE.md) |
| S8-UG-2 | Must | PASSED | Windows/PyCharm и Linux/macOS инструкции; последние две ОС явно не запускались. [Доказательство](docs/USERGUIDE.md) |
| S8-UG-3 | Must | PASSED | AES6режимов,хеши/сравнение,HMAC verify,PBKDF2,AAD; все основные сценарии исполнены из wheel. [Доказательство](verification/sprint8_demo_final2.json) |
| S8-UG-4 | Must | PASSED | Таблица типичных ошибок/причин/действий и кодов0/1/2. [Доказательство](docs/USERGUIDE.md) |
| S8-UG-5 | Must | PASSED | Управление ключами/nonce,выбор режима,соль/c/пароль,argv/stdout/Python риски. [Доказательство](docs/USERGUIDE.md) |
| S8-UG-6 | Must | PASSED | Краткая таблица команд,с выбором режимов и строгими форматами. [Доказательство](docs/USERGUIDE.md) |
| S8-UG-7 | Should | PASSED | OpenSSL/GPG сравнены; OpenPGP-совместимость не заявляется,enc-GCM не выдуман. [Доказательство](docs/USERGUIDE.md) |
| S8-QA-1 | Must | PASSED | 35 модулей проверены;compare_digest/CSPRNG/аутентификация/секреты/cleanup;два найденных дефекта исправлены. [Доказательство](verification/sprint8_security_audit.json) |
| S8-QA-2 | Must | PASSED | Границы GCM/KDF/CTR,ошибки состояний/типов и память;C-специфичность сторонней native-библиотеки оговорена. [Доказательство](verification/sprint8_security_audit.json) |
| S8-QA-3 | Must | PASSED | Runtime pycryptodome4.3.0;dev setuptools82.0.1/wheel0.46.3/packaging26.3/coverage7.18.0 зафиксированы,версии инструментов документированы. [Доказательство](requirements-dev.txt) |
| S8-QA-4 | Must | PASSED | История8 спринтов/версий/коммитов и текущие исправления. [Доказательство](CHANGELOG.md) |
| S8-QA-5 | Should | PASSED | Правила изменения кода/тестов/доказательств и подачи вклада. [Доказательство](CONTRIBUTING.md) |
| S8-QA-6 | Should | PASSED | Ответственное раскрытие,передача безсекретных репродукций и границы гарантий. [Доказательство](SECURITY.md) |
