# AES-128-GCM в CryptoCore (Спринт 6)

Реализован собственный GCM по SP 800-38D поверх существующего AES128 одного блока. GHASH/GF, J0, inc32, GCTR и потоковые фазы реализованы в Python; готовый AES-GCM используется только независимыми тестами. Проект учебный, сертификация не заявляется. Нормативные ссылки, расхождения ТЗ и анализ угроз: [SPRINT6_CONTRACTS.md](SPRINT6_CONTRACTS.md).

## CLI

```powershell
cryptocore --algorithm aes --mode gcm --encrypt --key 2b7e151628aed2a6abf7158809cf4f3c --aad aabbcc --input message.bin --output message.gcm
cryptocore --algorithm aes --mode gcm --decrypt --key 2b7e151628aed2a6abf7158809cf4f3c --aad aabbcc --input message.gcm --output restored.bin
```

Ключ примера публичный: для реальных данных нужен секретный случайный AES-ключ. При отсутствии --key на encrypt сохраняется прежняя генерация ключа и его однократный вывод; храните его отдельно. Decrypt всегда требует ключ. Параметр --aad необязателен, по умолчанию пуст; это hex-байты, не текст. Для всех остальных режимов --aad запрещён. Новый флаг --nonce не добавлен.

Формат обычного файла: `nonce12 || ciphertext || tag16`, минимум28 байт; длина ciphertext равна длине plaintext, PKCS#7 отсутствует. CLI генерирует nonce через CSPRNG, явный --iv на encrypt запрещён. Без --iv decrypt читает префикс12. С явным --iv длиной12 вход **строго** `ciphertext || tag16` без префикса. Никаких эвристик определения формата. Это удобно для внешних EVP-результатов; префиксный файл не следует подавать повторно как raw.

При успешной операции с явным ключом stdout пуст, код0. Ошибка аутентификации: stderr `cryptocore: error: Authentication failed`, код1. Аргументы/hex/длины — код2. IO-ошибка — код1. При отказе plaintext не выводится, нового выходного файла нет, существующий не меняется. Нельзя использовать один файл/жёсткую ссылку как input/output.

## Потоковый API

```python
from cryptocore.modes.gcm import GCMEncryptor, GCMDecryptor

# key и nonce подготовлены вызывающим кодом; nonce нельзя повторять с key.
enc = GCMEncryptor(key, nonce)
enc.update_aad(b"header part 1")
enc.update_aad(b"part 2")
ciphertext = enc.update(b"message")
tag = enc.finalize()  # bytes16

with GCMDecryptor(key, nonce) as dec:
    dec.update_aad(b"header part 1")
    dec.update_aad(b"part 2")
    dec.update(ciphertext)  # возвращает None
    dec.finalize(tag)       # AuthenticationError при несовпадении
    plaintext = dec.read()  # только после успешного тега
```

AAD должен поступать до первого update данных, включая пустой update. Допускаются произвольные разбиения, но после finalize/ошибки контекст использовать нельзя. `GCMDecryptor.read(size)` принимает 1..65536; повторяйте до b"". Перед finalize читать нельзя — контекст закрывается. Всегда используйте with/close для очистки ciphertext-снимка. `GCMAuthenticator` отдельно поддерживает update_aad/update_ciphertext/finalize или verify; он не возвращает plaintext. Удобные encrypt/decrypt функции принимают полные bytes и предназначены для небольших данных.

GCMDecryptor удерживает ciphertext на временном диске; RAM не растёт с длиной AAD/данных. До правильного тега plaintext не вычисляется. Затем читается **тот же** приватный снимок, не заново исходный путь. Успешный файловый результат публикуется атомарно через temp/fsync/replace. Временные ресурсы закрываются при ошибках чтения/записи/проверки.

## Границы и безопасность

- AES-128: key16, tag16. API nonce: 1..2^61-1 байт; длины !=12 обрабатываются через GHASH. CLI nonce всегда12.
- Plaintext/ciphertext <=2^36-32 байт, AAD <=2^61-1 байт. Контролируется бюджет <=2^32-2 блоков гаммы. inc32 не затрагивает старшие96 бит.
- Нельзя повторять nonce с одним ключом. Для случайных96 бит соблюдайте предел2^32 шифрований на ключ суммарно по всем экземплярам (§8.3). CLI не ведёт глобальный журнал: учёт и ротация остаются вашей обязанностью. Для переменных коротких API nonce соблюдайте отдельные правила §8.2; короткий случайный nonce не является безопасной рекомендацией.
- AAD аутентифицируется, но не шифруется. Повтор уже аутентифицированного сообщения сам по себе не обнаруживается: replay-защита требует внешнего контекста/счётчика в AAD.
- Огромный AAD подаётся по API порциями; --aad ограничен argv и памятью CLI. Ресурсный API-тест не доказывает передачу огромного hex через shell.
- compare_digest защищает сравнение тегов; Python/GHASH-таблицы не гарантируют постоянное время и уничтожение секретов. Нельзя считать прохождение KAT нормативной сертификацией.

Источники KAT: tests/vectors/nist_gcm_sources.json. Результаты/память/совместимость: [SPRINT6_REPORT.md](SPRINT6_REPORT.md).
