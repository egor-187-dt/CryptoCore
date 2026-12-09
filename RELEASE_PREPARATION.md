# Подготовленный релиз1.0.0 — ожидает разрешения

Свежие результаты9 декабря и ограничения приведены в [RELEASE_NOTES_v1.0.0.md](RELEASE_NOTES_v1.0.0.md). Финальный index подготовлен,но commit,tag,push и GitHub Release не выполнены. Сетевое чтение GitHub завершалось reset/timeout; актуальный remote ещё нужно проверить перед публикацией. Локальный HEAD остаётся на принятом С7,a0f3223baef286e43720199fcb0d00fdf81154ac.

## Повторяемая сборка на Windows

Нужны версии из requirements-dev.txt. Выберите новые,ещё не существующие каталоги. Экспорт берётся из проверенного index без создания коммита; core.autocrlf переопределяется только этой командой. Значение epoch относится к ZIP timestamps,а не подменяет дату/время тестирования.

```powershell
$releaseExport = Join-Path (Get-Location) 'artifacts/repro_manual_1/source'
New-Item -ItemType Directory -Path $releaseExport | Out-Null
git -c core.autocrlf=false checkout-index --all --prefix="$($releaseExport.Replace('\','/'))/"
$releasePriorEpoch = $env:SOURCE_DATE_EPOCH
$releasePriorSeed = $env:PYTHONHASHSEED
try {
    $env:SOURCE_DATE_EPOCH = '1796033844'
    $env:PYTHONHASHSEED = '0'
    .\.venv\Scripts\python.exe -m pip wheel --no-index --no-build-isolation --no-deps $releaseExport --wheel-dir artifacts/repro_manual_1/wheels
    if ($LASTEXITCODE -ne 0) { throw 'Wheel build failed' }
    Get-FileHash artifacts/repro_manual_1/wheels/cryptocore-1.0.0-py3-none-any.whl -Algorithm SHA256
} finally {
    $env:SOURCE_DATE_EPOCH = $releasePriorEpoch
    $env:PYTHONHASHSEED = $releasePriorSeed
}
```

Ожидаемый SHA256: `7bcadec1021ce80db4f90a0ad6fe746d7e4b482252aad02f7f63630d5fd2fc23`. Две независимые сборки этой процедуры фактически выполнены. Все40 файлов wheel совпадают по содержимому с историческим wheel30 ноября; его общий SHA остаётся прежним из-за других ZIP timestamps. Ничего из originals/raw_exports/локальных68 результатов не требуется установленному приложению.

## Готовые материалы публикации

- Commit message: `Complete CryptoCore Sprint 8 and Release v1.0.0`.
- Annotated tag: `v1.0.0`,на финальный одобренный commit.
- GitHub Release title: `CryptoCore v1.0.0`.
- Release notes: RELEASE_NOTES_v1.0.0.md.
- Assets: только `cryptocore-1.0.0-py3-none-any.whl` и `SHA256SUMS` из `artifacts/release_v1/resume_20261209/release_assets/`.
- Приватные оригиналы,локальные результаты,окружения и большие данные никогда не загружаются в GitHub Release.

Ниже — согласуемая последовательность,**сейчас не исполнялась**. До неё нужны отдельное разрешение,успешный fetch,проверка отсутствия чужих изменений/занятого тега и повторная проверка утверждённого index.

```text
git fetch origin
git diff --cached --check
git commit -m "Complete CryptoCore Sprint 8 and Release v1.0.0"
git tag -a v1.0.0 -m "CryptoCore v1.0.0"
git push origin master
git push origin refs/tags/v1.0.0
```

GitHub CLI сейчас отсутствует; системное ПО для публикации не устанавливалось. После отдельного разрешения Release можно оформить через официальный веб-интерфейс репозитория,проверив целевой tag и прикрепив только указанные публичные assets. Создание даже draft Release заранее не выполнялось.

## Сохранность и локальная воспроизводимость исследования

Сохранены336 исходных файлов и68 прежних локальных результатов. Полный обычный набор168 тестов использует также локальные raw-оригиналы и средства независимой проверки; это не скрытая runtime-зависимость wheel. Если передаётся приватный комплект доказательств,его нельзя публиковать вместе с assets. Исторический verification/README.md сохранён по SHA; актуальные пояснения вынесены в verification/RELEASE_V1_GUIDE.md.
