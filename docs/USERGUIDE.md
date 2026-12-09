# Руководство пользователя CryptoCore 1.0.0

CryptoCore — учебная библиотека и файловая CLI Python3.14. AES-128 использует библиотечный один блок; режимы, SHA256/SHA3, HMAC/PBKDF2 реализованы самостоятельно. GUI, сервер и парольное шифрование контейнера отсутствуют. [API](API.md), [разработка/тесты](DEVELOPMENT.md), [демонстрация](../DEMO_GUIDE.md), [ограничения безопасности](../SECURITY.md).

## Установка Windows / PyCharm

Откройте существующий каталог CryptoCore в PyCharm. В Settings → Project → Python Interpreter выберите Python3.14 либо существующий `.venv\Scripts\python.exe`. Не создавайте проект заново поверх файлов. Для новой копии без окружения, из корня PowerShell:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pip install --no-build-isolation -e .
.\.venv\Scripts\cryptocore.exe --help
```

Если .venv уже существует, используйте его; не пересоздавайте без необходимости. Активация необязательна, изменение PATH/политик Windows не требуется. Runtime `pycryptodome==4.3.0`; версии инструментов зафиксированы в requirements-dev.txt. Префикс команд ниже — фактический путь к установленному executable.

Сборка wheel и отдельная установка (каталог manual_install_1 должен быть новым):

```powershell
.\.venv\Scripts\python.exe -m pip wheel --no-build-isolation --no-deps . --wheel-dir artifacts/manual_install_1/wheels
.\.venv\Scripts\python.exe -m venv artifacts/manual_install_1/venv
.\artifacts\manual_install_1\venv\Scripts\python.exe -m pip install artifacts/manual_install_1/wheels/cryptocore-1.0.0-py3-none-any.whl
.\artifacts\manual_install_1\venv\Scripts\python.exe -m pip check
.\artifacts\manual_install_1\venv\Scripts\cryptocore.exe derive --help
```

Обычный wheel не использует src, verification или инструменты из artifacts как источник реализации. Для offline install нужен отдельно сохранённый подходящий wheel PyCryptodome; фактические команды финальной offline-проверки будут в verification/sprint8_packaging.json. Кэш pip/окружение/сборку в Git не включайте.

## Linux/macOS: инструкции, не заявление о проверенной платформе

Нужен установленный Python3.14 и совместимый PyCryptodome4.3.0. Эти ОС в текущей Windows-приёмке **не запускались**. Последовательность установки по стандартным интерфейсам Python/pip:

```sh
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pip install --no-build-isolation -e .
.venv/bin/cryptocore --help
.venv/bin/python -m pip wheel --no-build-isolation --no-deps . --wheel-dir dist
```

В командах ниже заменяйте Windows executable на `.venv/bin/cryptocore`, пути — на POSIX-формат. Подтверждённая среда — Windows/Python3.14. Тесты блокировок Windows, PSAPI/Job Object и некоторые внешние инструменты имеют отдельные платформенные ограничения; инструкции для другой ОС не означают, что её полный тестовый набор прошёл.

## Подготовка демонстрационных данных

Все следующие ключи публичны и пригодны только для демонстрации. Создайте каталог и бинарный файл:

```powershell
New-Item -ItemType Directory -Force artifacts/manual_demo | Out-Null
.\.venv\Scripts\python.exe -c "from pathlib import Path; Path('artifacts/manual_demo/message.bin').write_bytes(bytes(range(256)))"
```

Для путей/паролей с пробелами используйте кавычки вашей shell; Unicode-пароль кодируется UTF8 без нормализации. Не подставляйте секреты в построенные строки команд.

## AES-128: все режимы

Исходный синтаксис **не имеет подкоманды enc**. Ключ16 байт =32 hex-символа. Вызовите корневой cryptocore с --algorithm aes:

```powershell
.\.venv\Scripts\cryptocore.exe --algorithm aes --mode cbc --encrypt --key 2b7e151628aed2a6abf7158809cf4f3c --input artifacts/manual_demo/message.bin --output artifacts/manual_demo/cbc.enc
.\.venv\Scripts\cryptocore.exe --algorithm aes --mode cbc --decrypt --key 2b7e151628aed2a6abf7158809cf4f3c --input artifacts/manual_demo/cbc.enc --output artifacts/manual_demo/cbc.out
.\.venv\Scripts\python.exe -c "from pathlib import Path; assert Path('artifacts/manual_demo/message.bin').read_bytes() == Path('artifacts/manual_demo/cbc.out').read_bytes()"
```

Аналогично замените `--mode cbc` на ecb/cfb/ofb/ctr. Исполняемый examples/demo.py реально вызывает каждый из шести режимов, включая GCM, и проверяет байты. CBC/ECB используют PKCS#7; CFB — CFB-128; OFB/CTR/CFB не дополняют последний блок. CTR имеет полный128-битный big-endian счётчик. Эти пять режимов не аутентифицируют данные; неверный ключ/подмена могут остаться незамеченными.

Без --key на encrypt генерируется случайный AES-ключ16, который сразу **один раз** печатается `[INFO] Generated random key: HEX`. Сохраните его безопасно: в ciphertext ключ не записывается. На decrypt ключ обязателен. Предупреждение о слабом пользовательском ключе идёт в stderr и ключ не меняет.

IV при encrypt генерируется CSPRNG, `--iv` запрещён. Формат ECB: C; CBC/CFB/OFB/CTR:IV16∥C. Decrypt без --iv читает префикс; с явным --iv IV_HEX ожидает **сырой C без префикса**. Угадывания нет. ECB --iv не принимает. Чтобы расшифровать внешний OpenSSL C, передайте тот же IV через --iv. Полные примеры внешней совместимости сохранены в README.md; тесты используют реальный OpenSSL.

## GCM и AAD

```powershell
.\.venv\Scripts\cryptocore.exe --algorithm aes --mode gcm --encrypt --key 2b7e151628aed2a6abf7158809cf4f3c --aad aabbcc --input artifacts/manual_demo/message.bin --output artifacts/manual_demo/message.gcm
.\.venv\Scripts\cryptocore.exe --algorithm aes --mode gcm --decrypt --key 2b7e151628aed2a6abf7158809cf4f3c --aad aabbcc --input artifacts/manual_demo/message.gcm --output artifacts/manual_demo/restored.bin
```

Файл: nonce12∥C∥tag16, минимум28 байт, без padding. CLI использует новый случайный nonce12 для каждого encrypt, но не ведёт глобального реестра: уникальность на ключ и его ротация — ответственность приложения. Повтор nonce разрушает безопасность. Успешная выборка1000 nonce не гарантирует невозможность коллизии.

AAD необязателен (по умолчанию bytes пустой длины), задаётся строгим hex, а не строкой `database_version`. Он не шифруется, но аутентифицируется. Для неверного AAD используйте другой **корректный** hex, например aabbcd; нечётный/неhex ввод — другая ошибка парсинга. При явном decrypt --iv NONCE_HEX ожидается только C∥tag16. Переменные nonce и огромный порционный AAD доступны в API, не в фиксированном файловом формате/неограниченном argv.

Подмена nonce/C/tag/AAD или неверный ключ дают exit1, Authentication failed и отсутствие plaintext в stdout. Новый output не создаётся, прежний сохраняется. Перед decrypt используется приватный стабильный снимок C; plaintext вычисляется после проверки. Временные ресурсы очищаются по возможности ОС. Аутентификация не обеспечивает replay-защиту и не скрывает длины.

## SHA-256 и SHA3-256; сравнение хешей

```powershell
.\.venv\Scripts\cryptocore.exe dgst --algorithm sha256 --input artifacts/manual_demo/message.bin
.\.venv\Scripts\cryptocore.exe dgst --algorithm sha3-256 --input artifacts/manual_demo/message.bin --output artifacts/manual_demo/message.sha3
.\.venv\Scripts\python.exe -c "import hashlib; from pathlib import Path; p=Path('artifacts/manual_demo/message.bin'); expected=hashlib.sha3_256(p.read_bytes()).hexdigest(); actual=Path('artifacts/manual_demo/message.sha3').read_text(encoding='utf-8').split()[0]; assert actual == expected"
```

Результат:64 lowercase hex, **два пробела**, исходный путь, LF. --output пишет те же UTF8/LF байты вместо stdout. --input - читает бинарный stdin. Обычный dgst требует алгоритм и не принимает параметры шифрования/ключ. Отдельного hash --verify нет: сравните с доверенным эталоном, hashlib или внешней sum-утилитой. Незащищённый хеш рядом с подменённым файлом не подтверждает отправителя.

## HMAC-SHA256

```powershell
.\.venv\Scripts\cryptocore.exe dgst --hmac --key 0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b --input artifacts/manual_demo/message.bin --output artifacts/manual_demo/message.mac
.\.venv\Scripts\cryptocore.exe dgst --hmac --key 0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b --input artifacts/manual_demo/message.bin --verify artifacts/manual_demo/message.mac
$LASTEXITCODE
```

HMAC использует секретный общий ключ произвольной длины в строгом hex. Default алгоритм с --hmac — sha256; другие алгоритмы отвергаются. Генерация:64 lowercase hex, **один пробел**, исходный путь, LF. --verify читает полный256-битный тег из первого токена UTF8/BOM записи до1МиБ; имя файла игнорируется, проверяемые данные задаёт --input. Успех:exit0 и `[OK] HMAC verification successful`; несовпадение:exit1 и сообщение stderr. --output/--verify взаимоисключающие. Пустой/короткий ключ — вычислительный тест, не безопасная рекомендация.

Измените один бит файла и повторите verify: должен быть отказ. Исполняемый examples/demo.py делает это и отдельно проверяет сохранность output при подмене GCM. HMAC не шифрует и не заменяет цифровую подпись. AES-CMAC не реализован как невыбранный Could; вымышленных --cmac-команд нет.

## PBKDF2 и ключи разных назначений

```powershell
.\.venv\Scripts\cryptocore.exe derive --algorithm pbkdf2 --password passwd --salt 73616c74 --iterations 1 --length 64 --output artifacts/manual_demo/derived.key
```

Это официальный публичный RFC7914 KAT, **не эксплуатационный пароль/итерации**. Правильное значение64 байт приведено в KDF.md и проверяется examples/demo.py. Default:pbkdf2,100000 итераций,32 байта. Допустимо1…1000000 по явному согласованию;1M реально проверен,2M не обязателен. --salt отсутствует →16 случайных байт; --salt= означает явно пустой salt. Salt — чётный hex обоих регистров без пробелов/0x/text fallback.

--output содержит только сырые байты DK, без salt/hex/заголовка. Stdout **всегда** KEY_HEX, два пробела,SALT_HEX,LF, в том числе с output. Сохраните salt,c,dkLen отдельно: случайный salt нужен для восстановления. Пароль в argv может остаться в истории shell; ключ — в журнале терминала. Дополнительного чтения пароля из файла/окружения нет (Could).

Используйте качественные пароли и актуальные эксплуатационные рекомендации;100000 — default задания, не универсальная гарантия. PBKDF2 повышает стоимость перебора, но не увеличивает энтропию пароля. API derive_key получает Ke16/Km32 через разные context encryption/authentication; одинаковый context при другой длине даёт префикс, а не независимое назначение. Схема задана курсом и не является HKDF. Пример с EtM: API.md/KDF.md. CLI не добавляет парольное шифрование и новый контейнер.

## Неполадки и коды

| Симптом | Причина и действие |
| :-- | :-- |
| executable не найден | Используйте полный путь к правильному venv; проверьте выбранный interpreter и установку wheel |
| exit2 | Проверьте --help, обязательные параметры, hex,32 hex AES-key, IV16/nonce12, один флаг операции; уберите неизвестный enc/--cmac |
| input отсутствует/нечитаем, exit1 | Проверьте путь/кавычки/права и блокировку другим приложением |
| output не записывается, exit1 | Проверьте существование каталога, доступ/свободное место и блокировки; исправьте причину, не удаляйте готовые доказательства |
| Authentication failed | Проверьте ключ,AAD,формат prefixed/raw и целостность; не используйте непроверенный plaintext, не обходите тег |
| PKCS#7 error | Неверный ключ/повреждённый padded C; это не полноценная аутентификация |
| HMAC verification failed | Не совпали данные/ключ/полный тег; имя в записи не определяет input |
| derive сообщает диапазон | Используйте целые1…1M и положительную длину; bytes и число блоков различаются |
| test runner exit2 | Обязательная внешняя проверка пропущена; изучите JSON/лог, не объявляйте полный успех |
| coverage ниже порога | Изучите обе отдельные метрики и пропущенные ветви, добавьте содержательные тесты; не исключайте модули |

УспехCLI=0; обработанная ошибка операции=1; ошибка argparse=2. Ошибка stdout после завершённого replace не отменяет уже опубликованный файл. Ошибки очистки/нехватка ресурсов не являются успехом.

## Практики безопасности

Для аутентифицированных операций предпочитайте существующий GCM; ECB нужен для обучения. Не используйте реальные данные с публичными ключами примеров. Храните ключи отдельно от C/тегов, с ограниченным доступом, не в Git/журналах; разделяйте Ke/Km и назначения context. Не повторяйте IV/nonce с ключом, учитывайте объём/число вызовов и меняйте ключ заранее. Формат не хранит парольные параметры, AAD, версию приложения или счётчик повторов: их согласует приложение. Ошибки не доказывают, что всякая неверная комбинация ключей обнаружима (особенно EtM с правильным Km и неверным Ke). Python не гарантирует стирание всех копий секретов/constant-time/защиту от side channels. Учебная проверка не заменяет профессиональный независимый аудит.

## Шпаргалка

| Задача | Синтаксис после cryptocore |
| :-- | :-- |
| AES encrypt/decrypt | `--algorithm aes --mode MODE --encrypt/--decrypt --key HEX --input IN --output OUT` |
| GCM/AAD | Предыдущая строка с `--mode gcm --aad HEX`; nonce только автоматически на encrypt |
| Внешний raw C | Decrypt с `--iv HEX`, вход без префикса |
| Хеш | `dgst --algorithm sha256/sha3-256 --input IN [--output OUT]` |
| MAC | `dgst --hmac --key HEX --input IN [--output OUT]` |
| Проверка MAC | `dgst --hmac --key HEX --input IN --verify RECORD` |
| KDF | `derive --password TEXT [--salt HEX] [--iterations N] [--length BYTES] [--algorithm pbkdf2] [--output OUT]` |
| Помощь | `--help`, `dgst --help`, `derive --help` |

Знак `/` в шпаргалке означает выбор одного значения, не буквальный аргумент. IV/GCM/AAD правила различаются; общий формат сам не угадывается.

## Сравнение с OpenSSL и GPG

OpenSSL enc поддерживает обычные режимы; тестовый адаптер отделяет IV-префикс CryptoCore и использует одинаковый padding. GCM у enc отсутствует, поэтому реальная совместимость проверяется OpenSSL EVP, не вымышленной enc-командой. OpenSSL kdf задаёт digestSHA256,hexpass/hexsalt,iter,keylen и бинарный результат; сравниваются байты DK, не оформление stdout с salt.

GPG работает с OpenPGP-форматами и собственным управлением ключами/сообщениями; файл CryptoCore не становится GPG/OpenPGP-сообщением. GPG не нужен пакету и в текущем тестировании не запускался; совместимость с ним не заявляется. CryptoCore — учебные компоненты/простые согласованные форматы, не замена инструменту управления секретами или протоколу обмена.
