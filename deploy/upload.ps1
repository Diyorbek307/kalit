# Загрузка кода на сервер и установка/обновление.
# Пример:  .\deploy\upload.ps1 -Server root@203.0.113.10 -Domain showroom.example.uz
# Нужны встроенные в Windows 10/11 tar, scp и ssh.
param(
  [Parameter(Mandatory = $true)][string]$Server,
  [Parameter(Mandatory = $true)][string]$Domain
)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)

$archive = Join-Path $env:TEMP 'showroom.tgz'
# Только код и проекты. База (data/), секреты (.env) и черновики (founder/) не уходят.
tar -czf $archive server web projects deploy .env.example
if ($LASTEXITCODE -ne 0) { throw 'tar не смог собрать архив' }

scp $archive "${Server}:/tmp/showroom.tgz"
if ($LASTEXITCODE -ne 0) { throw 'scp: не удалось загрузить архив' }

ssh $Server "mkdir -p /opt/showroom && tar -xzf /tmp/showroom.tgz -C /opt/showroom && rm /tmp/showroom.tgz && bash /opt/showroom/deploy/setup.sh $Domain"
if ($LASTEXITCODE -ne 0) { throw 'Установка на сервере завершилась с ошибкой (см. вывод выше)' }

Remove-Item $archive
Write-Host "`nГотово: https://$Domain/?p=demo  ·  админка: https://$Domain/admin/"
