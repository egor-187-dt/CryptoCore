# Изменения CryptoCore

## 1.0.0

First completed release after all eight sprints. Package metadata and public version synchronized; no cryptographic/API/format changes. Publication copies anonymize local paths while preserving raw evidence and separate SHA-256 values. A new isolated-wheel regression and coverage are recorded in RELEASE_V1_REPORT.md. No automatic GitHub Release/tag.

История основана на исходных спринтах, Git и сохранённых отчётах. Даты — контрольные точки, не обещание даты публикации каждой версии.

## Спринт 8 — финальная интеграция, 2026-11-30, версия API0.3.0

- Добавлены docs/API.md,USERGUIDE.md,DEVELOPMENT.md, исполняемая демонстрация, правила участия и раскрытия уязвимостей, итоговые отчёты приёмки.
- Зафиксирован согласованный C25: отдельно>90% строк и>90% ветвей всех runtime-модулей с дочерними CLI, без исключения кода ради процента.
- Добавлены сквозные сценарии password→иерархия→AES/GCM/HMAC/хеши и защитные границы EtM/GCM/IO.
- Исправлена публикация неполного ciphertext при fault-injected коротком write старого AES file_io: проверяется каждый write, прежний output сохраняется. Криптографические алгоритмы/форматы не изменены. Неуспешное воспроизведение и проверки исправления сохранены.
- Исправлено раскрытие переданного ключа в диагностике argparse при неизвестных аргументах и недопустимых значениях: выводится причина без самого значения. Четыре воспроизведения и проверка исправления сохранены; обязательный успешный вывод ключей не меняется.
- Сохранены прежние доказательства STS, больших файлов и1M PBKDF2; их проверка не выдаётся за новый тяжёлый запуск. Финальные фактические результаты — FINAL_TEST_REPORT.md.

## Спринт 7 — 2026-11-30,0.3.0

Собственный PBKDF2-HMAC-SHA256, заданная HMAC context/counter-иерархия, derive,strict hex salt,raw output. Default100k,диапазон1…1M по прямому согласованию. RFC7914 вместо несовместимых SHA1-векторовRFC6070,C19.151 PASSED,22 Must/3 Should;1M реально выполнен. Публикация:a0f3223baef286e43720199fcb0d00fdf81154ac. SPRINT7_REPORT.md.

## Спринт 6 — 2026-11-25,0.2.0

Собственные AES128-GCM/GHASH/inc32,потоковый AAD,безопасный snapshot-before-decrypt,EtM Ke16/Km32/tag32 с согласованным C18.2250 GCM KAT,OpenSSL EVP,реальный AAD96МиБ+1 под64МиБлимитом;126 PASSED. Публикация:845033f6f5894b97b0ec56047a1f428294f7bdc6. SPRINT6_REPORT.md.

## Спринт 5 — 2026-11-20

Собственный HMAC-SHA256, dgst --hmac/--verify, RFC4231,реальный HMAC-файл96МиБ+1 под64МиБлимитом.104 PASSED. Публикация:720cc74f13949c01de9aeea7dd9fac0b2ab05e80. SPRINT5_REPORT.md.

## Спринт 4 — 2026-11-16

Собственные SHA256/SHA3-256,потоковый snapshot API,dgst,366 Short/Long KAT и Monte Carlo,внешние sum-утилиты;оба полных файла1 000 000 001байт.85 PASSED. Публикация:55e390b8c8308cefde39d894900907910c348bdd. SPRINT4_REPORT.md.

## Спринты 1–3 — 2026-11-06…09,0.1.0

- С1:устанавливаемый CLI,AES128 одного блока изPyCryptodome,собственный ECB/PKCS#7,потоковый/атомарный IO;25 PASSED.
- С2:CBC/CFB128/OFB/CTR,IV16-префикс,OpenSSL оба направления;44 PASSED.
- С3:os.urandom CSPRNG,автоматические ключи и IV;окончательно57/57 Must после настоящего NIST STS2.1.2,15 семейств/188 подтестов на100МБ;62 PASSED. Ранние BLOCKED/SKIPPED сохраняют исторический смысл. Публикация этапа1:5d61bc62b8b2f3c811b2c9ede4fc965bc0f7affc.

SPRINT1_REPORT.md–SPRINT3_REPORT.md,NIST_STS_REPORT.md,STAGE1_AUDIT.md содержат подробные даты, параметры и ограничения. Отсутствие коммита в старом тексте отчёта означает состояние на момент его подготовки, не текущее состояние Git.

Фактическая проверка1.0.0: 168 PASSED,0 FAILED,0 ERROR,0 SKIPPED за 762.363776с; строки 1237/1239=99.83857950%; ветви 350/352=99.43181818%. Два новых теста подтверждают согласованность версии и неизменность измерений при обезличивании. Подробности: RELEASE_V1_REPORT.md.

## Контроль после паузы,2026-12-09

Исправлены63 Git index CRLF/LF расхождения; исходные байты доказательств и численные результаты сохранены. Восстановлен исторический verification/README.md,его новое руководство вынесено отдельно. Новая регрессия: 168 PASSED, 0 FAILED, 0 ERROR, 0 SKIPPED; 419.146063 с; 1237/1239 строк = 99.83857950%; 350/352 ветвей = 99.43181818%. Две независимые сборки byte-identical. Коммит,тег,push и GitHub Release ещё не создавались.
