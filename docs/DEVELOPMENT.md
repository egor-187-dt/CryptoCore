# Разработка и воспроизводимость CryptoCore

Release 1.0.0: [RELEASE_V1_REPORT.md](../RELEASE_V1_REPORT.md). [Evidence privacy and original SHA](../PRIVACY_PROVENANCE.md). Earlier S8 results below refer to version 0.3.0; a new isolated-wheel regression is required for 1.0.0.

Проект Python3.14/Windows с layout src/cryptocore, setuptools и console entry point cryptocore.cli:main. [API](API.md), [пользователь](USERGUIDE.md), [архитектура](../ARCHITECTURE.md), [правила изменений](../CONTRIBUTING.md). Исходные requirements/sprints/m1.md–m8.md — высший источник; уточнения отделены в реестре и SPRINT6/7/8_CONTRACTS.md.

## Окружение и зависимости

Runtime:Python3.14,pycryptodome==4.3.0. Сборка:setuptools==82.0.1,wheel==0.46.3,packaging==26.3. Покрытие:coverage==7.18.0. Проверены Python3.14.0 и Windows11/AMD Ryzen7 5800U. Dev-версии зафиксированы requirements-dev.txt; пакет не зависит от coverage или внешних проверочных программ при обычном запуске.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pip install --no-build-isolation -e .
.\.venv\Scripts\python.exe -m pip check
```

Не устанавливайте в глобальный Python, не меняйте системный PATH/реестр. Точный список фактических пакетов/версий и offline wheel будет в verification/sprint8_packaging.json. PyCryptodome предоставляет только AES-block; готовые SHA/HMAC/PBKDF2/GCM допускаются как независимые эталоны тестов, не рабочая реализация.

Внешняя верификация: Git2.51.0.windows.2,OpenSSL3.5.3,sha256sum из Git for Windows,sha3sum1.05 из Digest::SHA3/portable Strawberry Perl5.42.3.1. Исторический NIST STS2.1.2 собран переносимым Zig0.17.1. Точные SHA/источники: verification/sprint4_sha3sum_toolchain.json,nist_sts_toolchain.json,nist_sts_source.json. Компилятор/Perl/данные — локальные средства проверки, не зависимости wheel. Ничего из них не устанавливайте заново без необходимости. OPENSSL_EXE/CRYPTOCORE_LIBCRYPTO можно задать только окружению тестового процесса; не публикуйте секреты в env-файлах.

## Структура и стиль

src/cryptocore содержит библиотеку и CLI/IO; tests/unit — математика/границы, integration — настоящие CLI/FS/внешние инструменты, vectors — авторитетные несекретные KAT, run_tests.py — общий unittest-runner. docs/examples/demo.py исполняет документированные сценарии. tools содержит воспроизводимые средства экспериментов и аудита, не runtime-реализацию.

Сохраняйте Python docstrings для модулей, понятные имена, небольшие изменения, отделение криптоядра от путей/argv. Документируйте units/типы/состояние после ошибок. Не копируйте заглушки/ошибочные примеры ТЗ. Public API перечислен в API.md, внутренние `_` модули всё равно входят в аудит и покрытие. Новый алгоритм/формат без требования не добавляется. Ключи/IV/nonce — bytes в API, hex в CLI; исходные интерфейсы и сериализация не меняются без согласования.

## Тесты одной командой

Из корня проекта, выбрав свободное имя:

```powershell
.\.venv\Scripts\python.exe -B tests/run_tests.py --report verification/local_final_tests.json
```

Runner действительно запускает весь набор, выводит каждый test ID, сохраняет JSON/лог и SHA исходников. Exit0 — полный успех,1 — failures/errors,2 — обязательная проверка пропущена. Отчёт не перезаписывается. Число unittest methods отличается от числа подслучаев/KAT. Ошибки/skip не скрываются. Новые тесты воспроизводят дефект до исправления и проверяют после; полный прогон обязателен после изменения поведения.

Исторические NIST STS и гигабайтные SHA/HMAC/GCM-прогоны не повторяются без изменения их вычислительных зависимостей. Регрессия проверяет доказательства, хеши и ограничения. Успешный1M PBKDF2 С7 сохранён;2M не требуется. Чистая новая копия полного аудита требует также внешние инструменты и сохранённые доказательства:68 локальных результатов не являются скрытой зависимостью установленного приложения. Передайте их отдельно вместе с проверкой SHA. Отсутствие обязательного доказательства — неполная приёмка, не повод skip/xfail или вымышленных PASSED.

## Покрытие

```powershell
.\.venv\Scripts\python.exe -B tools/run_coverage_sprint8.py --run-id local_repeat_1
```

Конфигурация .coveragerc включает **все35 runtime-модулей**, в том числе private kernels, CLI и IO, source=cryptocore,branch=true,patch=subprocess,core=sysmon,без omit/exclude. Отдельные дочерние CLI тоже измеряются. Результаты объединяются с нормализацией src/site-packages путей. Данные/HTML/XML находятся в artifacts/sprint8/coverage/RUN_ID, небольшой JSON — verification/sprint8_coverage_RUN_ID.json, тесты — sprint8_tests_RUN_ID.json. Запуски последовательные, существующие имена защищены. Не изменяйте исходники во время прогона.

C25 прямо согласован: covered_lines/num_statements **строго>90%**, отдельно covered_branches/num_branches **строго>90%**. Доля проверяется без округления; смешанный процент покрытия не заменяет два критерия. Это не все возможные пути исполнения. Никакие рабочие модули/обработчики/строки не исключаются ради порога. Протокольные/абстрактные ветви, которые остаются непокрытыми, раскрываются в отчёте, а не исполняются искусственно только ради100%.

Coverage7.18 также автоматически объединяет данные при формировании отчётов: инструмент применяет --keep-combined и отдельно сохраняет снимки process fragments. В первом предварительном запуске автоматическое объединение сохранило общую SQLite-базу, а временные fragments были удалены самим инструментом; JSON/HTML/XML и полные результаты сохранены. Это не новый запуск STS и не потеря исходных verification.

## Профилирование и ресурсы

Бенчмарки фиксируют реальные байты, время, peak working set/private commit и независимую сверку. Не добавляйте SLA, которого нет в ТЗ. Память зависит от API: потоковые state/chunk ограничены, one-shot bytes и DK занимают место пропорционально результату. Профили/HTML/XML/данные/бинарные компиляторы остаются в artifacts. Длительные проверки запускайте последовательно с промежуточной фиксацией и удержанием от сна; снятие флага — в finally. Прерванный прогон обозначается INTERRUPTED/NOT_VERIFIED, не PASSED.

## Сборка и проверка wheel

USERGUIDE.md содержит ручные команды. Финальное средство tools/verify_sprint8_wheel.py собирает новый wheel, проверяет состав/совпадение35 .py, отдельно устанавливает offline зависимости и пакет, проверяет imports/API/CLI из другого cwd без src в sys.path, запускает документационные примеры и полную регрессию с покрытием. Для повторения выбирайте свободный run-id; имя final относится только к фактическому финальному прогону. Не повторяйте уже завершённую тяжёлую проверку без причины.

Финальные документы: SPRINT8_REPORT.md,FINAL_ACCEPTANCE_REPORT.md,FINAL_TEST_REPORT.md,DEMO_GUIDE.md. Матрица сохраняет199 исходных ID/приоритетов; каждый новый PASSED ссылается на конкретное доказательство. Historical отчёты не редактируются задним числом. Обновляйте PROGRESS_CHECKPOINT.md после крупных шагов; коммит/push только по отдельной команде пользователя.


## Итоговый релиз1.0.0

Актуальные фактические результаты и команды: ../RELEASE_V1_REPORT.md. Для текущей приёмки используется tools/audit_release.py --check-only; tools/audit_final.py остаётся историческим аудитором предрелизной версии0.3.0. Исходный исследовательский комплект и raw/public SHA: ../PRIVACY_PROVENANCE.md. В Git не допускаются профили пользователей,сырые журналы,виртуальные окружения или бинарные данные. Пакет1.0.0 не имеет runtime-зависимости от исследовательского комплекта.


## Контроль9 декабря2026

После изменения .gitattributes Git index нужно явно обновить по проверенному списку с --renormalize,не меняя исходные байты. tools/verify_release_index.py --report FREE_FILE.json проверяет реальные staged blobs против рабочих файлов и сканирует их; существующий отчёт не перезаписывается. Все tests/vectors теперь сохраняют исходные байты,как requirements/verification/Markdown. Последние результаты и воспроизводимый SOURCE_DATE_EPOCH — RELEASE_NOTES_v1.0.0.md. Оригинальный verification/README.md сохранён по историческому SHA; текущее руководство — verification/RELEASE_V1_GUIDE.md.
