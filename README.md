# CryptoCore

Release 1.0.0: [RELEASE_V1_REPORT.md](RELEASE_V1_REPORT.md). [Evidence privacy and original SHA](PRIVACY_PROVENANCE.md). Earlier S8 results below refer to version 0.3.0; a new isolated-wheel regression is required for 1.0.0.

Финальная документация Спринта8: [API всех модулей](docs/API.md), [установка и CLI](docs/USERGUIDE.md), [разработка и воспроизводимость](docs/DEVELOPMENT.md), [демонстрация](DEMO_GUIDE.md), [изменения](CHANGELOG.md), [правила участия](CONTRIBUTING.md), [безопасность](SECURITY.md). Фактическая итоговая приёмка — [FINAL_ACCEPTANCE_REPORT.md](FINAL_ACCEPTANCE_REPORT.md), результаты тестов/покрытия — [FINAL_TEST_REPORT.md](FINAL_TEST_REPORT.md). Согласованный C25 измеряет отдельно>90% строк и>90% ветвей всех runtime-модулей, не все возможные пути. Старые числа в разделах спринтов — датированные исторические результаты.

Спринт7 добавил собственный PBKDF2-HMAC-SHA256 и заданную учебную иерархию ключей. Версия API/пакета —1.0.0; Спринт8 завершает интеграцию, аудит и документацию без смены криптографических форматов. Текущие параметры и ограничения: [KDF](KDF.md), [уточнения С7](SPRINT7_CONTRACTS.md), [отчёт С7](SPRINT7_REPORT.md), [уточнения С8](SPRINT8_CONTRACTS.md). Предыдущие возможности сохранены: [GCM](GCM.md), [EtM](ENCRYPT_THEN_MAC.md), [уточнения С6](SPRINT6_CONTRACTS.md), [отчёт С6](SPRINT6_REPORT.md).

Учебная потоковая CLI-утилита шифрования файлов AES-128, хеширования SHA-256/SHA3-256 и аутентификации HMAC-SHA256. Режимы AES и хеш-функции реализованы в проекте; библиотека предоставляет только AES-блок.

## Получение ключей (Спринт 7)

PBKDF2 повторяет собственный HMAC-SHA256, повышая стоимость перебора пароля; salt мешает повторно использовать предвычисления между записями. Алгоритм не создаёт энтропию из слабого пароля. Сохраняйте salt и параметры для последующего восстановления ключа.

```powershell
cryptocore derive --password 'public demonstration only' --iterations 100000 --length 32
cryptocore derive --algorithm pbkdf2 --password passwd --salt 73616c74 --iterations 1 --length 64 --output derived.key
```

Вторая команда — публичный RFC7914 KAT, не безопасные параметры эксплуатации. Её фактический ожидаемый результат приведён в [KDF.md](KDF.md). По умолчанию: pbkdf2, 100000 итераций, 32 байта; без --salt CSPRNG генерирует 16 случайных байтов. Salt задаётся строгим hex, --salt= означает явно пустой salt. Диапазон итераций 1…1000000 установлен пользователем; минимум 1 — вычислительная граница, не безопасная рекомендация. 100000 — default задания, не универсальная гарантия: эксплуатационные параметры выбирают по рекомендациям, оборудованию и допустимой задержке.

Stdout: KEY_HEX, два пробела, SALT_HEX и LF. --output пишет ровно сырые байты ключа, без salt/hex/заголовка; stdout с ключом сохраняется. Пароль в argv может попасть в историю shell, ключ — в журнал терминала. Не записывайте их в диагностические логи и Git. Пустые/короткие salt и пароли допустимы для тестов, непригодны для рекомендуемого безопасного использования. Python не гарантирует стирание всех копий секретов или постоянное время исполнения.

```python
from cryptocore.kdf import pbkdf2_hmac_sha256, derive_key
from cryptocore.csprng import generate_random_bytes
salt = generate_random_bytes(16)
master = pbkdf2_hmac_sha256(b"public demonstration only", salt, 100000, 32)
ke = derive_key(master, "encryption", 16)
km = derive_key(master, "authentication", 32)
```

Иерархия использует заданную HMAC(context∥counter)-конструкцию, не HKDF. Для разных назначений обязательны разные context; при одном context короткий ключ — префикс длинного. Абсолютная невозможность коллизий не заявляется. EtM принимает эти отдельные ключи через прежний API; автоматическое парольное шифрование не добавлено. Память PBKDF2 не растёт с числом итераций за счёт истории U, но зависит от входных данных и размера результата.

Запуск регрессии (выберите ещё не существующее имя отчёта):

```powershell
.\.venv\Scripts\python.exe -B tests/run_tests.py --report verification/sprint7_repeat.json
```

Точные команды сборки и независимых проверок: [TESTING.md](TESTING.md).

## AES-GCM и AAD (Спринт 6)

GCM обеспечивает конфиденциальность и аутентификацию. AAD аутентифицируется, но остаётся открытым. Для одного ключа nonce нельзя повторять; CLI генерирует случайные12 байт через CSPRNG, а управление сроком жизни ключа остаётся обязанностью пользователя. 1000 уникальных nonce в тесте не доказывают невозможность коллизий.

```powershell
.\.venv\Scripts\cryptocore.exe --algorithm aes --mode gcm --encrypt --key 2b7e151628aed2a6abf7158809cf4f3c --aad aabbcc --input message.bin --output message.gcm
.\.venv\Scripts\cryptocore.exe --algorithm aes --mode gcm --decrypt --key 2b7e151628aed2a6abf7158809cf4f3c --aad aabbcc --input message.gcm --output restored.bin
```

Это публичный демонстрационный ключ, не секрет для реальных данных. Формат — `nonce12 || C || tag16`, без PKCS#7. При decrypt с явным --iv вход строго `C || tag16` без nonce-префикса. Неверный корректный hex AAD, nonce, ключ, ciphertext или tag вызывают код1 и Authentication failed; plaintext не выдаётся и существующий выходной файл сохраняется. Некорректный hex — отдельная ошибка аргументов, код2. Огромный AAD обрабатывается порциями через API, а не через неограниченный argv. Подробнее: [GCM.md](GCM.md).

EtM доступен как `cryptocore.aead.encrypt_then_mac.EncryptThenMAC` с отдельными Ke16 и Km32, полным HMAC-тегом32 и однозначным MAC-входом, включающим режим/IV/длины/C/AAD. Новый файловый формат и CLI для EtM не вводятся. [API, расхождение с упрощённой формулой и ограничения](ENCRYPT_THEN_MAC.md). Обычный EtM не гарантирует обнаружения неверного только Ke при правильном Km. Constant-time Python, уничтожение ключей и сертификация не заявляются.

## Установка и сборка (PowerShell, Python 3.14)

Из корня проекта, используя существующее виртуальное окружение:

```powershell
.\.venv\Scripts\python.exe -m pip install setuptools==82.0.1 wheel==0.46.3 packaging==26.3
.\.venv\Scripts\python.exe -m pip install --no-build-isolation -e .
.\.venv\Scripts\python.exe -m pip wheel --no-build-isolation --no-deps . --wheel-dir dist
.\.venv\Scripts\Activate.ps1
cryptocore --help
```

Без активации используйте `.\.venv\Scripts\cryptocore.exe`. Runtime: Python 3.14 и `pycryptodome==4.3.0`. Сборка: setuptools 82.0.1, wheel 0.46.3, packaging 26.3. Тесты: стандартный unittest; внешний OpenSSL нужен только для совместимости. Глобальная настройка Windows не требуется.

## Спринт 1: ECB

Ровно один из `--encrypt`/`--decrypt`. Ключ — 32 hex-символа (16 байт); поддерживается только AES-128. В С1/С2 ключ был обязательным для обеих операций; с С3 при шифровании он может генерироваться (см. ниже). `--algorithm`, `--mode`, `--input`, `--output` обязательны. Вход/выход бинарные, пути с пробелами заключайте в кавычки.

```powershell
cryptocore --algorithm aes --mode ecb --encrypt --key 000102030405060708090a0b0c0d0e0f --input plain.bin --output cipher.bin
cryptocore --algorithm aes --mode ecb --decrypt --key 000102030405060708090a0b0c0d0e0f --input cipher.bin --output restored.bin
.\.venv\Scripts\python.exe -c "from pathlib import Path; assert Path('plain.bin').read_bytes() == Path('restored.bin').read_bytes()"
```

Для воспроизводимого примера сначала создайте `plain.bin`:

```powershell
.\.venv\Scripts\python.exe -c "from pathlib import Path; Path('plain.bin').write_bytes(bytes(range(256)))"
```

ECB-файл содержит только шифртекст с PKCS#7: полный блок padding добавляется и к пустому/кратному входу. Собственная логика разбивает поток на блоки, каждый вызов PyCryptodome обрабатывает только 16 байт. AES-раунды не реализуются заново. ECB предназначен для учебного изучения; режим не обеспечивает аутентификацию.

При неверном формате/аргументах код 2, при ошибке IO/padding — 1, при успехе — 0. Диагностика идёт в stderr. Выход публикуется через временный файл только после успеха; прежний output сохраняется при сбое. Одинаковые вход/выход и файловые алиасы отклоняются.

## Спринт 2: CBC, CFB-128, OFB, CTR

`--mode` принимает `cbc`, `cfb`, `ofb`, `ctr` и прежний `ecb`. CBC использует PKCS#7; CFB (сегмент 128 бит), OFB и CTR не дополняют данные, длина C равна длине входа. CTR увеличивает весь 128-битный big-endian счётчик из IV, отказывает при его исчерпании. Все режимы написаны в проекте, готовые библиотечные режимы служат только эталонами в тестах.

При шифровании IV генерируется через единый CSPRNG (`os.urandom(16)`), записывается перед C; пользовательский `--iv` запрещён. При расшифровании без `--iv` из файла снимаются первые 16 байт. При явном hex `--iv` **весь вход** считается сырым C без префикса. Угадывания формата нет. ECB IV не принимает и сохраняет прежний формат.

```powershell
cryptocore --algorithm aes --mode cbc --encrypt --key 2b7e151628aed2a6abf7158809cf4f3c --input plain.bin --output cbc.bin
cryptocore --algorithm aes --mode cbc --decrypt --key 2b7e151628aed2a6abf7158809cf4f3c --input cbc.bin --output restored.bin
```

Те же вызовы с `--mode cfb`, `--mode ofb`, `--mode ctr` используют соответствующий режим. Неверная длина IV, усечённый заголовок и неверный CBC padding — ошибки; повреждение потокового C не обнаруживается без аутентификации (see the implemented GCM/EtM contracts).

### Воспроизводимая совместимость с OpenSSL для всех четырёх режимов

```powershell
.\.venv\Scripts\python.exe -m unittest tests.integration.test_s2_io_openssl.ModesOpenSSLTests -v
```

Этот сценарий реально выполняет оба направления для CBC, CFB-128, OFB, CTR на длинах 0/1/15/16/17/256, проверяет точные байты C и восстановленного файла. Для ручной проверки CBC:

```powershell
.\.venv\Scripts\python.exe -c "from pathlib import Path; d=Path('cbc.bin').read_bytes(); Path('iv.hex').write_text(d[:16].hex()); Path('raw.bin').write_bytes(d[16:])"
$ivHex = Get-Content -Raw iv.hex
openssl enc -aes-128-cbc -d -nosalt -K 2b7e151628aed2a6abf7158809cf4f3c -iv $ivHex -in raw.bin -out openssl-restored.bin
openssl enc -aes-128-cbc -nosalt -K 2b7e151628aed2a6abf7158809cf4f3c -iv $ivHex -in plain.bin -out openssl-cipher.bin
cryptocore --algorithm aes --mode cbc --decrypt --key 2b7e151628aed2a6abf7158809cf4f3c --iv $ivHex --input openssl-cipher.bin --output restored.bin
```

Для остальных режимов заменить `cbc` соответственно на `cfb`, `ofb`, `ctr`. OpenSSL `-aes-128-cfb` означает CFB-128, не CFB8; CTR использует полный IV/счётчик. Проверку равенства файлов выполнять Python-командой из примера С1. OpenSSL не получает IV-префикс как часть C и не использует парольный заголовок `Salted__`.

## Тестирование

### Спринт 4: SHA-256 и SHA3-256

Хеши реализованы в проекте по FIPS 180-4 и FIPS 202, без библиотечного вычисления хеша. SHA-256 обрабатывает блоки 64 байта, SHA3-256 — rate 136 байт с capacity 512 бит и доменным суффиксом SHA3 `0x06`. Оба результата имеют 256 бит: общая оценка стойкости к коллизиям — 128 бит, к поиску прообраза — 256 бит. Обычный хеш не удостоверяет отправителя; для подлинности нужен MAC. SHA-256 не следует использовать как `H(key || message)`.

```powershell
.\.venv\Scripts\cryptocore.exe dgst --algorithm sha256 --input plain.bin
.\.venv\Scripts\cryptocore.exe dgst --algorithm sha3-256 --input plain.bin --output plain.sha3
.\.venv\Scripts\python.exe -m unittest tests.unit.test_s4_sha256 tests.unit.test_s4_sha3 tests.integration.test_s4_dgst -v
```

Формат: 64 строчных hex-символа, **два пробела**, исходный путь, перевод строки. `--output` записывает те же UTF-8/LF байты вместо stdout. `--input -` читает бинарный stdin; аргументы шифрования у `dgst` запрещены. Файлы читаются по 65536 байт; результат публикуется атомарно, при ошибке прежний output сохраняется. Для библиотечного API доступны `cryptocore.hash.SHA256` и `SHA3_256`: `update(bytes) -> None`, `digest() -> bytes`, `hexdigest() -> str`, независимый `copy()`. Повторный digest не меняет состояние, после него можно продолжать update.

Оригинальные byte-oriented NIST KAT (ShortMsg, LongMsg и Monte Carlo) находятся в `tests/vectors/nist/`, происхождение и SHA-256 файлов — в `SOURCES.json`. Спринт 4 завершён: **21/21 Must PASSED**, полный файл 1 000 000 001 байт проверен обоими алгоритмами. Новая регрессия установленного wheel: **85 PASSED, 0 FAILED/ERROR/SKIPPED**. [Отчёт и доказательства](SPRINT4_REPORT.md), [состояние Этапа 2](STAGE2_PROGRESS.md). Спринт 5 завершён: **21/21 Must PASSED**, новая регрессия С1–С5 из wheel — **104 PASSED**, без ошибок и пропусков. [Отчёт С5](SPRINT5_REPORT.md). Спринт 6 реализован; фактическая приёмка — в SPRINT6_REPORT.md. This is the historical S6 checkpoint; current final results are linked above.

### Спринт 5: HMAC-SHA256

HMAC проверяет подлинность и целостность сообщения с общим **секретным ключом**. Реализована конструкция RFC 2104: `SHA256((K0 xor opad) || SHA256((K0 xor ipad) || message))`, где ключ длиннее 64 байт сначала хешируется, короткий дополняется нулями, `ipad=0x36`, `opad=0x5c`. Используется собственная SHA-256 CryptoCore; библиотека `hmac` предоставляет только `compare_digest` для сравнения тегов. Эталонные векторы — [RFC 4231](https://www.rfc-editor.org/rfc/rfc4231.html).

Пример PowerShell с публичным демонстрационным ключом (для настоящих данных нужен отдельный случайный секретный ключ):

```powershell
New-Item -ItemType Directory -Force artifacts/hmac-demo | Out-Null
[System.IO.File]::WriteAllBytes((Join-Path (Get-Location) 'artifacts/hmac-demo/message.bin'), [System.Text.Encoding]::UTF8.GetBytes('message'))
$macKey = '00112233445566778899aabbccddeeff00112233445566778899aabbccddeeff'
.\.venv\Scripts\cryptocore.exe dgst --algorithm sha256 --hmac --key $macKey --input artifacts/hmac-demo/message.bin
.\.venv\Scripts\cryptocore.exe dgst --algorithm sha256 --hmac --key $macKey --input artifacts/hmac-demo/message.bin --output artifacts/hmac-demo/message.mac
.\.venv\Scripts\cryptocore.exe dgst --algorithm sha256 --hmac --key $macKey --input artifacts/hmac-demo/message.bin --verify artifacts/hmac-demo/message.mac
$LASTEXITCODE
```

Генерация выдаёт `64_строчных_hex_символа INPUT_FILE_PATH` с **одним пробелом** и LF, либо записывает те же UTF-8 байты через `--output`. Обычный хеш сохраняет два пробела. `--verify FILE` читает полный 256-битный тег из первого hex-токена UTF-8 файла; допускаются BOM, пробельные символы и верхний регистр, имя файла игнорируется: проверяемые данные всегда задаёт `--input`. Размер записи ограничен 1 МиБ. Усечённые теги не принимаются. При совпадении stdout содержит `[OK] HMAC verification successful`, код 0; при несовпадении сообщение идёт в stderr, код 1. Ошибки аргументов дают код 2. `--verify` и `--output` несовместимы, ожидаемый MAC не перезаписывается.

Для `--hmac` алгоритм по умолчанию — `sha256`; явно выбранный `sha3-256` отклоняется. `--key` обязателен, строгий hex чётной длины, без пробелов или `0x`; размер не ограничен 16 байтами AES. Явно переданный пустой ключ математически поддерживается, но не обеспечивает секретности. Обычный `dgst` по-прежнему требует алгоритм и отвергает ключ. `--input -` поддерживает бинарный stdin. Файлы читаются по 65536 байт, результат публикуется атомарно после успешного чтения и записи.

API: `from cryptocore.mac import HMAC`; `context = HMAC(key_bytes)`, затем многократные `update(bytes)`, `digest()` (32 байта), `hexdigest()` (64 символа), `copy()`, `verify(expected_bytes) -> bool`. Получение digest не меняет контекст. Для реальных ключей используйте CSPRNG, например существующую `cryptocore.csprng.generate_random_bytes(32)`, и храните ключ отдельно от данных и MAC.

HMAC не шифрует данные; любой обладатель общего ключа может создавать корректные теги, поэтому это не цифровая подпись. Для защиты от повторов протокол должен аутентифицировать соответствующий контекст/номер сообщения. HMAC устраняет проблему наивного `SHA256(key || message)`. Ключ в командной строке может быть виден в истории shell и списке процессов. В Python не гарантируются очистка всех копий ключа и постоянное время всей реализации; безопасный helper используется именно для сравнения тегов. Учебная реализация не заменяет независимый аудит промышленного применения. AES-CMAC не реализован.

### Спринт 3: ключи и случайность

`cryptocore.csprng.generate_random_bytes(num_bytes: int) -> bytes` использует только `os.urandom()`, без некриптографического fallback. Все IV и автоматические AES-ключи получаются через эту функцию. Ошибка источника случайности останавливает операцию с понятным stderr; старый output сохраняется. ОС предоставляет криптографический источник; smoke-тесты распределения не доказывают стойкость генератора.

Без `--key` при шифровании генерируется 16-байтный ключ. Сразу после генерации stdout содержит **ровно одну** строку `[INFO] Generated random key: HEX`, затем продолжается шифрование. Пользователь обязан сохранить этот ключ самостоятельно: в файл с C он не включается. Для расшифрования `--key` всегда обязателен. При явном ключе поведение прежнее; повторяющиеся/последовательные байты вызывают предупреждение в stderr без изменения ключа.

```powershell
cryptocore --algorithm aes --mode ctr --encrypt --input plain.bin --output generated.bin
# Скопируйте 32 hex-символа из строки Generated random key вместо KEY_HEX ниже.
cryptocore --algorithm aes --mode ctr --decrypt --key KEY_HEX --input generated.bin --output restored.bin
```

`KEY_HEX` — обозначение фактически напечатанного ключа, не буквальный аргумент. В этом учебном этапе ключ печатается по явному Must; не сохраняйте его в общий журнал или систему контроля версий. Следующие спринты реализуются последовательно, по отдельной приёмке.

### Общий запуск

```powershell
.\.venv\Scripts\python.exe tests/run_tests.py
```

Проверки включают официальные NIST AES/ECB-векторы, padding, граничные длины, бинарные данные, CLI, атомарность и память. OpenSSL определяется через PATH, переменную `OPENSSL_EXE` или стандартное расположение Git for Windows. Наличие инструмента проверяется фактическим вызовом; при отсутствии внешний тест отмечается как пропущенный.

Теперь набор также проверяет все пять режимов, единый CSPRNG, 1000 ключей и 1000 IV без повторов, вес Хэмминга и инъекции сбоев. Runner возвращает 0 при полном успехе, 1 при провале тестов, **2 при пропуске обязательной внешней проверки**. Официальный NIST STS 2.1.2 выполнен 2026-11-09: все 15 семейств и 188 подтестов прошли на фиксированных 100 МБ. Историческая регрессия С1–С3: 62 PASSED, без ошибок/пропусков, код 0; 57/57 Must С1–С3 закрыты. Приёмочный тест сверяет сырые отчёты и их происхождение, а не подменяет STS smoke-проверкой. [NIST_STS_REPORT.md](NIST_STS_REPORT.md), [TESTING.md](TESTING.md). Ниже команда генерации старой отдельной выборки; она не воспроизводит принятый эксперимент, для него используйте сохранённые данные и процедуру отчёта:

```powershell
.\.venv\Scripts\python.exe tools/prepare_nist_data.py
.\.venv\Scripts\python.exe tests/run_tests.py --report verification/local.json
```

Сравнение ECB с OpenSSL (совпадающий PKCS#7, без `-nopad`):

Для ручных примеров `openssl` должен быть доступен в текущей оболочке. Если он установлен вместе с Git for Windows, можно задать только локальный alias PowerShell: `Set-Alias -Name openssl -Value 'C:\Program Files\Git\usr\bin\openssl.exe'`. Тестовый runner находит этот путь самостоятельно.

```powershell
openssl enc -aes-128-ecb -nosalt -K 000102030405060708090a0b0c0d0e0f -in plain.bin -out openssl.bin
.\.venv\Scripts\python.exe -c "from pathlib import Path; assert Path('cipher.bin').read_bytes() == Path('openssl.bin').read_bytes()"
```

Официальные источники векторов: [NIST SP 800-38A, приложение F](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-38a.pdf), [FIPS 197](https://doi.org/10.6028/NIST.FIPS.197-upd1). Только Python-вариант требований применим к этому проекту.
