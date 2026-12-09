# API CryptoCore 1.0.0

Учебный пакет Python ≥3.14. Фактически проверяется Python3.14.0/Windows; другие ОС не объявляются проверенными. Runtime: PyCryptodome4.3.0 только для AES-блока. Все режимы, SHA256/SHA3, HMAC и KDF — собственные. Измеренные свойства и ограничения не являются сертификацией или независимым профессиональным аудитом. Полный список модулей/объявлений: [инвентаризация](../verification/sprint8_api_inventory.json). Публичные реэкспорты приведены ниже; модули с начальным `_` внутренние.

В сигнатурах этого руководства типы указаны также там, где исходник не имеет аннотации. Это описание контракта, не утверждение об автоматической runtime-проверке каждой аннотации. Длины — в байтах, hex относится только к CLI. В API бинарные данные передаются bytes, без скрытой кодировки/Unicode-нормализации. Примеры используют публичные фикстуры; для реальной работы нужны секретные ключи из CSPRNG. Возвращаемые bytes неизменяемы; Python не гарантирует уничтожение их копий.

## Зависимости

```mermaid
flowchart TD
 CLI[cli / dgst / derive] --> IO[file_io / digest_io / kdf_io / mac_io / aead.file_io]
 CLI --> RNG[csprng: os.urandom]
 IO --> MODES[ECB CBC CFB OFB CTR]
 IO --> GCM[GCM / GHASH / inc32]
 IO --> HASH[SHA256 / SHA3_256]
 IO --> MAC[HMAC]
 IO --> KDF[PBKDF2 / hierarchy]
 MODES --> AES[AES128: библиотечный один блок]
 GCM --> AES
 ETM[EncryptThenMAC] --> MODES
 ETM --> MAC
 KDF --> MAC
 MAC --> SHA[собственный SHA256]
```

## cryptocore и cryptocore.aes

`cryptocore.__version__` — строка1.0.0, совпадает с metadata установленного пакета. `cryptocore.aes.BLOCK_SIZE=16`.

| API | Параметры и назначение | Результат | Ошибки | Пример |
| :-- | :-- | :-- | :-- | :-- |
| `AES128(key: bytes) -> AES128` | Ключ ровно16 байт, подготовка AES128 расписания | Объект для одного блока | ValueError: неверный тип/размер ключа | `aes = AES128(key)` |
| `AES128.encrypt_block(block: bytes) -> bytes` | Ровно16 байт plaintext |16 байт ciphertext|ValueError: неверный блок|`cipher = aes.encrypt_block(bytes(16))`|
| `AES128.decrypt_block(block: bytes) -> bytes` | Ровно16 байт ciphertext |16 байт plaintext|ValueError: неверный блок|`plain = aes.decrypt_block(cipher)`|
| `encrypt_block(key: bytes, block: bytes) -> bytes` | Создаёт расписание и шифрует один блок |16 байт|ValueError: ключ/блок|`encrypt_block(key, bytes(16))`|
| `decrypt_block(key: bytes, block: bytes) -> bytes` | То же для расшифрования |16 байт|ValueError: ключ/блок|`decrypt_block(key, cipher)`|

```python
from cryptocore.aes import AES128, encrypt_block, decrypt_block
key = bytes.fromhex("2b7e151628aed2a6abf7158809cf4f3c")  # публичный NIST пример
aes = AES128(key)
cipher = aes.encrypt_block(bytes(16))
assert aes.decrypt_block(cipher) == bytes(16)
assert decrypt_block(key, encrypt_block(key, bytes(16))) == bytes(16)
```

Это примитив, без padding, IV и аутентификации. Не шифруйте реальные многоблочные сообщения независимыми AES-блоками.

## cryptocore.padding

`pad(data: bytes, block_size: int = 16) -> bytes` добавляет PKCS#7, включая полный блок к пустому/кратному входу. `unpad(data: bytes, block_size: int = 16) -> bytes` проверяет кратность/непустоту и каждый байт дополнения, возвращает исходные данные. block_size — целое1…255, bool недопустим. TypeError при не-bytes data, ValueError при размере/некорректном padding. Пример: `from cryptocore.padding import pad, unpad; assert unpad(pad(b"data")) == b"data"`. Padding не проверяет подлинность; ошибка padding не гарантирует обнаружение неверного ключа.

## cryptocore.csprng

`generate_random_bytes(num_bytes: int) -> bytes`: ровно num_bytes байтов от os.urandom, включая bytes пустой длины при0. TypeError для не-int/bool, ValueError для отрицательного значения, OSError при отказе/аномальном ответе ОС; огромные выделения могут дать MemoryError. Пример: `from cryptocore.csprng import generate_random_bytes; key = generate_random_bytes(16)`. Криптографического fallback нет. Статистические тесты и1000 уникальных образцов не доказывают невозможность коллизий.

## cryptocore.modes: ECB, CBC, CFB, OFB, CTR

Реэкспорты `ECB`, `CBC`, `CFB`, `OFB`, `CTR` определены соответственно в cryptocore.modes.ecb/cbc/cfb/ofb/ctr. `MODE_NAMES=("ecb","cbc","cfb","ofb","ctr")`; GCM использует отдельные классы следующего раздела.

| Класс/функция | Полная сигнатура и контракт |
| :-- | :-- |
| `cryptocore.modes.ecb.ECB` | `ECB(key: bytes, encrypt: bool) -> ECB`: key16, без IV, PKCS#7 |
| `cryptocore.modes.cbc.CBC` | `CBC(key: bytes, iv: bytes, encrypt: bool) -> CBC`: key16/iv16, PKCS#7 |
| `cryptocore.modes.cfb.CFB` | `CFB(key: bytes, iv: bytes, encrypt: bool) -> CFB`: сегмент128 бит, без padding |
| `cryptocore.modes.ofb.OFB` | `OFB(key: bytes, iv: bytes, encrypt: bool) -> OFB`: независимая от plaintext гамма, без padding |
| `cryptocore.modes.ctr.CTR` | `CTR(key: bytes, iv: bytes, encrypt: bool) -> CTR`: весь128-битный big-endian счётчик, без переполнения/повтора |
| `create_context` | `create_context(mode: str, key: bytes, encrypt: bool, iv: bytes | None = None) -> ECB | CBC | CFB | OFB | CTR`: выбирает один из пяти режимов; ECB отвергает IV |

Каждый класс предоставляет `update(data: bytes) -> bytes` (обработанные данные, возможно пустые) и `finalize() -> bytes` (последний блок/удалённый padding для ECB/CBC, иначе b''). Остатки гаммы и блоков сохраняются между update. Повторная finalize или update после неё — ValueError. Неверные key/iv/mode — ValueError, не-bool encrypt или не-bytes update — TypeError, усечённый/неверный padded ciphertext — ValueError. Исчерпание CTR — ValueError до повторного использования блока гаммы. При ошибке обработки отбрасывайте контекст: не все старые режимы обещают транзакционное восстановление состояния после исключения.

```python
from cryptocore.modes import create_context
from cryptocore.csprng import generate_random_bytes
key, iv = generate_random_bytes(16), generate_random_bytes(16)
enc = create_context("cbc", key, True, iv)
ciphertext = enc.update(b"message") + enc.finalize()
dec = create_context("cbc", key, False, iv)
assert dec.update(ciphertext) + dec.finalize() == b"message"
```

Тот же интерфейс действует у всех пяти классов; примеры CLI всех режимов находятся в USERGUIDE.md и исполняемом examples/demo.py. Эти режимы не аутентифицируют данные. ECB раскрывает структуру; случайный IV не исправляет отсутствие MAC. Для GCM нельзя подменять inc32 полным CTR.

## cryptocore.hash / sha256 / sha3_256

`SHA256() -> SHA256`, `SHA3_256() -> SHA3_256` доступны из cryptocore.hash и отдельных модулей. Начальное сообщение пустое. Свойства: digest_size32; SHA256.block_size64, name='sha256'; SHA3_256.block_size136, name='sha3-256'. SHA3 имеет суффикс0x06, это не Keccak-256.

| Методы обоих классов | Параметры/результат | Ошибки | Пример |
| :-- | :-- | :-- | :-- |
| `update(data: bytes) -> None` | Поглощает очередную порцию, без полного накопления входа | TypeError: не-bytes; у SHA256 ValueError при суммарной длине≥2^64 бит | `ctx.update(b"abc")` |
| `digest() -> bytes` |32 байта, исходное состояние не изменяет|MemoryError при нехватке ресурсов|`raw = ctx.digest()`|
| `hexdigest() -> str` |64 lowercase hex|Те же ресурсные ошибки|`text = ctx.hexdigest()`|
| `copy() -> SHA256 / SHA3_256` | Независимая копия состояния/хвоста | Ресурсные ошибки | `snapshot = ctx.copy()` |

```python
from cryptocore.hash import SHA256, SHA3_256
for algorithm in (SHA256, SHA3_256):
    ctx = algorithm(); ctx.update(b"a"); ctx.update(b"bc")
    snapshot = ctx.copy()
    assert snapshot.digest() == ctx.digest()
    assert bytes.fromhex(ctx.hexdigest()) == ctx.digest()
```

После digest разрешён новый update. Память состояния/хвоста ограничена при порционных update; сам аргумент data уже находится у вызывающего. Обычный хеш не удостоверяет отправителя и не заменяет MAC.

## cryptocore.mac / cryptocore.mac.hmac

`HMAC(key: bytes) -> HMAC` — собственный HMAC-SHA256 с ключом произвольной допустимой длины; >64 байт хешируется, короткий дополняется нулями. TypeError для не-bytes. Пустой ключ математически допустим, эксплуатационно небезопасен. Свойства: block_size64,digest_size32,name='hmac-sha256'.

Методы: `update(data: bytes) -> None`, `digest() -> bytes`, `hexdigest() -> str`, `copy() -> HMAC` имеют потоковый/snapshot-контракт хешей выше; результат всегда32 байта/64 hex. `verify(expected: bytes) -> bool` сравнивает binary-тег через hmac.compare_digest; для не-bytes TypeError, неверный/усечённый тег даёт False. Результаты можно получать многократно, затем продолжать update; ресурсные ошибки и предел сообщения SHA256 сохраняются.

```python
from cryptocore.mac import HMAC
mac = HMAC(bytes.fromhex("0b" * 20)); mac.update(b"Hi There")
tag = mac.digest()
assert mac.copy().verify(tag)
assert bytes.fromhex(mac.hexdigest()) == tag
```

HMAC не шифрует и не является цифровой подписью. Общий секрет позволяет обоим участникам создавать теги. Постоянное время заявляется только как использование стандартного helper для сравнения, не свойство всей Python-реализации.

## cryptocore.aead и cryptocore.modes.gcm

`AuthenticationError() -> AuthenticationError` — подкласс ValueError без параметров, сообщение всегда `Authentication failed`. Не используется для раскрытия причины несовпадения тега. Неверные вычислительные параметры могут давать отдельные TypeError/ValueError до проверки аутентичности.

Все GCM-классы: key bytes16, nonce bytes длиной1…2^61−1, nonce12 рекомендуется; проверять уникальность nonce на ключ обязан вызывающий. Поддерживается только tag16. MAX_DATA_BYTES=2^36−32, MAX_AAD_BYTES=MAX_NONCE_BYTES=2^61−1, MAX_BLOCKS=2^32−2. Пределы относятся к byte-oriented API; общий бюджет вызовов/ротация ключей и отсутствие повторов не обеспечиваются глобальным реестром.

| API | Параметры, результат и состояние | Ошибки/пример |
| :-- | :-- | :-- |
| `inc32(block: bytes) -> bytes` | Блок16, меняются только младшие32 бита modulo2^32 | TypeError/ValueError; `inc32(bytes(16))` |
| `gf_multiply(x: int, y: int) -> int` | Два unsigned128 элемента, полином x^128+x^7+x^2+x+1 | ValueError для типа/bool/диапазона; `gf_multiply(1, 2)` |
| `GCMAuthenticator(key: bytes, nonce: bytes) -> GCMAuthenticator` | Потоковая аутентификация AAD затем ciphertext | TypeError/ValueError для параметров; `auth = GCMAuthenticator(key, nonce)` |
| `GCMAuthenticator.update_aad(data: bytes) -> None` | Порции AAD до первого update_ciphertext | TypeError/ValueError; `auth.update_aad(b"meta")` |
| `GCMAuthenticator.update_ciphertext(data: bytes) -> None` | Порции C, включая пустую завершают фазу AAD | TypeError/ValueError; `auth.update_ciphertext(ciphertext)` |
| `GCMAuthenticator.finalize() -> bytes` | Финализирует один раз, возвращает tag16 | ValueError после финализации/отказа; `tag = auth.finalize()` |
| `GCMAuthenticator.verify(tag: bytes) -> None` | Финализирует и проверяет tag16, при успехе None | AuthenticationError при неверном теге; ValueError при неверном состоянии; `auth.verify(tag)` вместо finalize |
| `GCMEncryptor(key: bytes, nonce: bytes) -> GCMEncryptor` | Потоковое шифрование, явный nonce | TypeError/ValueError; `enc = GCMEncryptor(key, nonce)` |
| `GCMEncryptor.update_aad(data: bytes) -> None` | Только фаза AAD | TypeError/ValueError; `enc.update_aad(b"meta")` |
| `GCMEncryptor.update(data: bytes) -> bytes` | Возвращает C той же длины; первый вызов даже с b'' завершает AAD | TypeError/ValueError; `ciphertext = enc.update(b"data")` |
| `GCMEncryptor.finalize() -> bytes` | Отдельный tag16, один раз | ValueError для состояния; `tag = enc.finalize()` |
| `GCMDecryptor(key: bytes, nonce: bytes) -> GCMDecryptor` | Создаёт приватный временный снимок C, plaintext ещё не вычисляется | TypeError/ValueError/OSError; всегда with или close |
| `GCMDecryptor.update_aad(data: bytes) -> None` | Потоковый AAD | TypeError/ValueError; `dec.update_aad(b"meta")` |
| `GCMDecryptor.update(data: bytes) -> None` | Сохраняет/аутентифицирует C, не выдаёт P | TypeError/ValueError/OSError; `dec.update(ciphertext)` |
| `GCMDecryptor.finalize(tag: bytes) -> None` | Подтверждает тег до чтения P | AuthenticationError/ValueError/OSError; `dec.finalize(tag)` |
| `GCMDecryptor.read(size: int = 65536) -> bytes` | Только после успеха; size1…65536; EOF=b'', после EOF объект закрыт | ValueError до проверки/при размере, OSError; `part = dec.read(4096)` |
| `GCMDecryptor.close() -> None` | Закрывает снимок, можно повторять | Возможна ошибка ОС при закрытии; `dec.close()` или with |
| `encrypt(key: bytes, nonce: bytes, plaintext: bytes, aad: bytes = b'') -> tuple[bytes, bytes]` | In-memory (C,tag), nonce передаётся отдельно | TypeError/ValueError; `c, t = encrypt(key, nonce, b"data", b"meta")` |
| `decrypt(key: bytes, nonce: bytes, ciphertext: bytes, tag: bytes, aad: bytes = b'') -> bytes` | Сначала проверяет снимок C, затем возвращает весь P | AuthenticationError/TypeError/ValueError/OSError; `p = decrypt(key, nonce, c, t, b"meta")` |

Ошибки потокового GCM делают контекст непригодным к продолжению. Convenience-функции возвращают полные bytes и расходуют память пропорционально сообщению; большие данные обрабатывайте GCMEncryptor/GCMDecryptor порциями. Огромный AAD возможен через update_aad, не через неограниченный CLI argv. Временный снимок содержит ciphertext; нельзя заменять его повторным чтением изменяемого внешнего файла после проверки.

```python
from cryptocore.csprng import generate_random_bytes
from cryptocore.modes.gcm import GCMEncryptor, GCMDecryptor, GCMAuthenticator
key, nonce = generate_random_bytes(16), generate_random_bytes(12)
enc = GCMEncryptor(key, nonce); enc.update_aad(b"meta")
ciphertext, tag = enc.update(b"data"), enc.finalize()
auth = GCMAuthenticator(key, nonce); auth.update_aad(b"meta")
auth.update_ciphertext(ciphertext); auth.verify(tag)
with GCMDecryptor(key, nonce) as dec:
    dec.update_aad(b"meta"); dec.update(ciphertext); dec.finalize(tag)
    assert dec.read() == b"data"
    assert dec.read() == b""
```

Повтор nonce с одним ключом раскрывает XOR plaintext и разрушает гарантии аутентификации. CLI не хранит историю nonce и не защищает от replay;1000 уникальных образцов не доказывают невозможности коллизий. GHASH/Python/table lookup не имеют доказанного constant-time. GCM не использует PKCS#7.

## cryptocore.aead.encrypt_then_mac

`EncryptThenMAC(encryption_key: bytes, mac_key: bytes, mode: str = 'ctr') -> EncryptThenMAC`: Ke16/Km32, режим один из пяти обычных, неверные ключи/режим — ValueError. Раздельное назначение ключей — обязанность приложения; пример иерархии ниже. Формат результата C∥tag32, IV и AAD передаются отдельно, файлового контейнера/CLI нет.

`encrypt(plaintext: bytes, iv: bytes, aad: bytes = b'') -> bytes`: полный C/tag, TypeError для не-bytes, ValueError для режима/IV/длины/счётчика. `decrypt(data: bytes, iv: bytes, aad: bytes = b'') -> bytes`: возвращает полный P только после проверки HMAC; AuthenticationError при усечении/подмене/неверном Km, TypeError/ValueError для недопустимых аргументов. ECB требует iv=b'', остальные iv16. Пустой plaintext/AAD поддерживается. Это one-shot API с памятью пропорционально сообщению, не файловый потоковый интерфейс.

`canonical_parts(mode: str, iv: bytes, ciphertext: bytes, aad: bytes) -> Iterator[bytes]`: ленивый генератор аутентифицируемых частей. Проверки TypeError/ValueError выполняются при итерации. DOMAIN=`b'CryptoCore-EtM\x00\x01'`; далее mode:u8,ivlen:u8,IV,clen:u64be,C,alen:u64be,AAD. Mode IDs1…5:ecb/cbc/cfb/ofb/ctr. Это согласованное расширение C18, не буквальный MAC(C∥AAD) и не стандартный новый протокол. Пример: `parts = list(canonical_parts('ctr', iv, ciphertext, b'meta'))`.

```python
from cryptocore.aead.encrypt_then_mac import EncryptThenMAC
from cryptocore.kdf import derive_key
from cryptocore.csprng import generate_random_bytes
master = generate_random_bytes(32)
etm = EncryptThenMAC(derive_key(master, "encryption", 16), derive_key(master, "authentication", 32))
iv = generate_random_bytes(16)
frame = etm.encrypt(b"data", iv, b"meta")
assert etm.decrypt(frame, iv, b"meta") == b"data"
```

Обычный EtM не key-committing: правильный Km с неверным только Ke может дать валидный MAC и неверный P. Replay-защита/глобальный учёт nonce не добавлены. Полное объяснение: [ENCRYPT_THEN_MAC.md](../ENCRYPT_THEN_MAC.md).

## cryptocore.kdf / pbkdf2 / hierarchy

`pbkdf2_hmac_sha256(password: bytes, salt: bytes, iterations: int, dklen: int) -> bytes` возвращает ровно dklen байт. Пустые password/salt вычислительно допустимы. iterations1…1000000, dklen1…137438953440=(2^32−1)×32. bool/неверные типы — TypeError, диапазоны — ValueError до PRF; недостаточные ресурсы — MemoryError. Все c итераций и ceil(dklen/32) блоков вычисляются собственным HMAC. Пример: `master = pbkdf2_hmac_sha256(b'public example', salt, 100000, 32)`.

`derive_key(master_key: bytes, context: str, length: int) -> bytes`: непустой secret master, непустой UTF8 context без нормализации, length в том же пределе счётчика; TypeError для типов, ValueError для пустоты/диапазона, UnicodeEncodeError для невалидного Unicode, MemoryError для ресурсов. Ti=HMAC(master,UTF8(context)∥INT32_BE(i)),i с1, конкатенация и усечение. Пример: `ke = derive_key(master, 'encryption', 16); km = derive_key(master, 'authentication', 32)`.

Это не HKDF/RFC5869 и не заявленное соответствие SP800-108. При одинаковом context короткий результат — префикс длинного; смена одной длины не разделяет назначения. Невозможность коллизий не гарантируется. PBKDF2 не увеличивает энтропию слабого пароля, salt и c надо сохранять. Default CLI100000 — учебное значение, не универсальная рекомендация безопасности. Буфер результата очищается по возможности, все immutable-копии не считаются стёртыми. Подробности/C19: [KDF.md](../KDF.md), [SPRINT7_CONTRACTS.md](../SPRINT7_CONTRACTS.md).

## Файловые workflow: cryptocore.file_io / digest_io / mac_io / kdf_io / aead.file_io

Все пути str или совместимые Path там, где указан Path; ошибки ОС распространяются как OSError. Результат во временном файле того же каталога публикуется os.replace после flush/fsync/close. Это не обещание гарантированной устойчивости при любой потере питания или стирания с диска. При ошибке до replace старый output сохраняется, временный очищается по возможности ОС.

| Функция | Контракт, ошибки и пример |
| :-- | :-- |
| `file_io.CipherContext` | Protocol для `update(data: bytes) -> bytes`, `finalize() -> bytes`; объект не конструируют. Пример типизации: `context: CipherContext = create_context('ecb', key, True)` |
| `file_io.transform_file(input_path: str | Path, output_path: str | Path, context_factory: Callable[[bytes], CipherContext], *, chunk_size: int = 65536, header_size: int = 0, output_prefix: bytes = b'') -> None` | Бинарный поток, header из того же handle, префикс, checked writes и атомарная публикация. chunk>0,header≥0, bool недопустим; ValueError при параметрах/алиасах/усечённом заголовке, ошибки контекста/OSError. Пример: `transform_file(src, dst, lambda _: create_context('ecb', key, True))` |
| `digest_io.check_output_path(input_path: str, output_path: str | None) -> None` | Проверяет алиасы, ValueError при совпадении/OSError при FS; input='-' допускает stdin. Пример: `check_output_path('message.bin', 'message.sha256')` |
| `digest_io.digest_input(input_path: str, context: SHA256 | SHA3_256 | HMAC, *, chunk_size: int = 65536) -> bytes` | Бинарные порции в update, затем digest; input='-' использует sys.stdin.buffer, который не закрывается. ValueError для chunk≤0/не-int, OSError/ошибки контекста. Пример: `digest_input('message.bin', SHA256())` |
| `digest_io.publish_text(output_path: str, text: str) -> None` | Атомарный UTF8/LF текст; OSError/ошибки кодировки. Пример для пустого файла: `publish_text('empty.sum', SHA256().hexdigest() + '  empty.bin\n')` |
| `digest_io.stdout_text(text: str) -> None` | UTF8/LF bytes в stdout.buffer или write текстового stream; OSError/UnicodeError при сбое. Пример: `stdout_text('status\n')` |
| `mac_io.read_expected_mac(path: str) -> bytes` | Первый64-hex токен UTF8/BOM, имя игнорируется, максимум1МиБ; возвращает32 байта. ValueError для размера/формата/кодировки,OSError при чтении. Пример: `expected = read_expected_mac('message.mac')` |
| `kdf_io.publish_key(output_path: str, key: bytes) -> None` | Ровно сырые bytes ключа, без salt/hex; checked writes. OSError при неполной записи/FS. Пример: `publish_key('derived.key', master)` |
| `aead.file_io.transform_gcm_file(input_path: str | Path, output_path: str | Path, key: bytes, encrypt: bool, nonce: bytes | None, aad: bytes = b'', *, chunk_size: int = 65536) -> None` | chunk1…65536, key16; encrypt получает nonce12 и пишет nonce12∥C∥tag16; decrypt nonce=None читает префикс, явный nonce12 означает сырой C∥tag16. Аутентификация снимка предшествует вычислению P. AuthenticationError при подмене/усечении,ValueError для параметров/алиасов,TypeError для bytes,OSError для IO. Пример: `transform_gcm_file(src, dst, key, True, generate_random_bytes(12), b'meta')` |

Пример файлового шифрования выше не создаёт готовый файл до успеха; при decrypt GCM destination-temp не создаётся до аутентификации. Все операции могут распространить MemoryError при нехватке памяти; системная ошибка очистки может помешать удалению временного ресурса. Временный snapshot ciphertext GCM может занимать место на диске.

## CLI-модули: cryptocore.cli / dgst / derive

`cli.hex16(value: str) -> bytes`:32 ASCII hex-символа, результат16 байт; ArgumentTypeError при формате. Пример: `hex16('00' * 16)`.

`cli.hex_bytes(value: str) -> bytes`: чётное число ASCII hex обоих регистров, включая пустую строку; ArgumentTypeError при пробелах/префиксе/посторонних символах. Пример: `hex_bytes('00ff')`.

`cli.build_parser() -> argparse.ArgumentParser`, `dgst.build_parser() -> argparse.ArgumentParser`, `derive.build_parser() -> argparse.ArgumentParser` создают реальные парсеры без обработки файлов. Пример для каждого: `parser = build_parser(); help_text = parser.format_help()`. Допустимые флаги и default описаны в USERGUIDE.md; parse_args при ошибке/--help возбуждает SystemExit.

`cli.main(argv: list[str] | None = None) -> int` копирует аргументы, при None берёт sys.argv[1:], маршрутизирует корневое AES-шифрование, dgst и derive. Пример: `code = cli.main(['dgst','--algorithm','sha256','--input','message.bin'])`.

`dgst.main(argv: list[str]) -> int`: хеш/HMAC/verify согласно USERGUIDE. Пример: `code = dgst.main(['--algorithm','sha256','--input','message.bin'])`.

`derive.main(argv: list[str]) -> int`: внутренний обработчик владеет переданным списком и очищает его; внешним вызывающим рекомендуется cli.main с копированием. Пример: `code = derive.main(['--password','public example','--salt=','--iterations','1'])`. Этот пример — только вычислительный тест, не безопасные параметры.

Обработчики возвращают0 при успехе,1 при обработанной ошибке операции; ошибки разбора аргументов возбуждают SystemExit(2), help — SystemExit(0). Прерывания/неожиданные системные ошибки не объявляются успешными. Пароли/ключи в argv и обязательный derive stdout видимы ОС/терминалу; API не обещает стереть исходный argv. Сбой stdout после публикации файла не откатывает уже завершённый replace. Дополнительной подкоманды enc и обычного hash --verify нет. AES-CMAC не реализован (Could).

## Внутренние модули и изменение контрактов

`hash._sha256.rounds` и `hash._keccak.permute` — внутренние математически равнозначные развёрнутые ядра; `modes._common`, `_padded`, `_stream` — внутренние проверки/базовые контексты; `kdf._common` — валидация и доступная очистка. Они включены в покрытие и аудит; их детали не являются обещанием стабильного внешнего API. Обновление форматов или публичных сигнатур требует согласования, регрессии и записи CHANGELOG, а не скрытого исправления исходного ТЗ.

## Module inventory / actual public declarations

| Module | Declared symbols | Stability |
| :-- | :-- | :-- |
| `cryptocore` | Package exports / module constants | Contracts documented above |
| `cryptocore.aead` | `AuthenticationError` | Contracts documented above |
| `cryptocore.aead.encrypt_then_mac` | `canonical_parts`, `EncryptThenMAC` | Contracts documented above |
| `cryptocore.aead.file_io` | `transform_gcm_file` | Contracts documented above |
| `cryptocore.aes` | `AES128`, `encrypt_block`, `decrypt_block` | Contracts documented above |
| `cryptocore.cli` | `hex16`, `hex_bytes`, `build_parser`, `main` | Contracts documented above |
| `cryptocore.csprng` | `generate_random_bytes` | Contracts documented above |
| `cryptocore.derive` | `build_parser`, `main` | Contracts documented above |
| `cryptocore.dgst` | `build_parser`, `main` | Contracts documented above |
| `cryptocore.digest_io` | `check_output_path`, `digest_input`, `publish_text`, `stdout_text` | Contracts documented above |
| `cryptocore.file_io` | `CipherContext`, `transform_file` | Contracts documented above |
| `cryptocore.hash` | Package exports / module constants | Contracts documented above |
| `cryptocore.hash._keccak` | `permute` | Internal; included in coverage |
| `cryptocore.hash._sha256` | `rounds` | Internal; included in coverage |
| `cryptocore.hash.sha256` | `SHA256` | Contracts documented above |
| `cryptocore.hash.sha3_256` | `SHA3_256` | Contracts documented above |
| `cryptocore.kdf` | Package exports / module constants | Contracts documented above |
| `cryptocore.kdf._common` | Package exports / module constants | Internal; included in coverage |
| `cryptocore.kdf.hierarchy` | `derive_key` | Contracts documented above |
| `cryptocore.kdf.pbkdf2` | `pbkdf2_hmac_sha256` | Contracts documented above |
| `cryptocore.kdf_io` | `publish_key` | Contracts documented above |
| `cryptocore.mac` | Package exports / module constants | Contracts documented above |
| `cryptocore.mac.hmac` | `HMAC` | Contracts documented above |
| `cryptocore.mac_io` | `read_expected_mac` | Contracts documented above |
| `cryptocore.modes` | `create_context` | Contracts documented above |
| `cryptocore.modes._common` | `validate_iv`, `xor_bytes` | Internal; included in coverage |
| `cryptocore.modes._padded` | `PaddedMode` | Internal; included in coverage |
| `cryptocore.modes._stream` | `StreamMode` | Internal; included in coverage |
| `cryptocore.modes.cbc` | `CBC` | Contracts documented above |
| `cryptocore.modes.cfb` | `CFB` | Contracts documented above |
| `cryptocore.modes.ctr` | `CTR` | Contracts documented above |
| `cryptocore.modes.ecb` | `ECB` | Contracts documented above |
| `cryptocore.modes.gcm` | `inc32`, `gf_multiply`, `GCMAuthenticator`, `GCMEncryptor`, `GCMDecryptor`, `encrypt`, `decrypt` | Contracts documented above |
| `cryptocore.modes.ofb` | `OFB` | Contracts documented above |
| `cryptocore.padding` | `pad`, `unpad` | Contracts documented above |
