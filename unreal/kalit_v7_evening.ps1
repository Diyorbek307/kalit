# Kalit v7: сборка -> пробы -> чистовой рендер. Запуск: Kalit-вечер-v7.bat [all|build|preview|final]
param([ValidateSet('all','build','preview','final')][string]$Stage='all', [string]$WB='5600', [string]$Expo='0.55', [int]$Spp=512, [string]$Lights='')
$proj = 'C:\Users\USER\Documents\Unreal Projects\KalitShowroom'
$bin = 'C:\Users\USER\Epic Games\UE_5.8\Engine\Binaries\Win64\'
$up = "`"$proj\KalitShowroom.uproject`""
function Start-Kalit([string]$exe, [string[]]$a) {
  if (Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue) { Write-Host 'Unreal уже открыт - закрой его и запусти снова.'; exit 3 }
  Start-Sleep 20   # прошлый экземпляр успевает отпустить кэш (DDC/Zen): запуск сразу после закрытия ронял редактор (19.12, Y-3D)
  $p = Start-Process ($bin + $exe) -ArgumentList $a -PassThru
  $null = $p.Handle; $p.PriorityClass = 'BelowNormal'; $p.WaitForExit()
}
function Test-Kalit([string]$flag) {
  if ($flag) { & python -I "$PSScriptRoot\check_v7.py" $flag | Out-Host } else { & python -I "$PSScriptRoot\check_v7.py" | Out-Host }
  if ($LASTEXITCODE -ne 0) { Write-Host 'Стоп: проверка не пройдена.'; exit 1 }
}
function Invoke-Library {
  $miss = "$(& python -I "$PSScriptRoot\check_v7.py" --missing)".Trim()
  if ($LASTEXITCODE -ne 0) { Write-Host 'Стоп: не удалось прочитать конфиги.'; exit 1 }
  if ($miss) {
    Write-Host "Импорт новых моделей: $miss"
    $env:KALIT_RENDER = $null; $env:KALIT_AUTO = '1'; $env:KALIT_LIB_ONLY = $miss
    Start-Kalit 'UnrealEditor-Cmd.exe' @($up, "-ExecutePythonScript=`"$PSScriptRoot\kalit_library.py`"", '-unattended', '-nosplash', '-nullrhi', "-abslog=`"$proj\Saved\Logs\kalit_v7_library.log`"")
    $env:KALIT_AUTO = $null; $env:KALIT_LIB_ONLY = $null
  }
  Test-Kalit '--library'
}
function Invoke-Build {
  Write-Host 'Сборка сцены...'
  $rep = "$proj\Saved\kalit_interior_report.txt"; $t0 = Get-Date
  $env:KALIT_RENDER = $null; $env:KALIT_AUTO = '1'
  Start-Kalit 'UnrealEditor-Cmd.exe' @($up, "-ExecutePythonScript=`"$PSScriptRoot\kalit_interior.py`"", '-unattended', '-nosplash', '-nullrhi', "-abslog=`"$proj\Saved\Logs\kalit_v7_build.log`"")
  $env:KALIT_AUTO = $null
  if (-not (Test-Path $rep) -or (Get-Item $rep).LastWriteTime -lt $t0) { Write-Host 'Сборка не дошла до конца: нет свежего отчёта.'; exit 1 }
  $bad = Select-String -Path $rep -Pattern 'ОШИБКА','НЕ импортировано','НЕТ МЕШЕЙ','нет в библиотеке' -Encoding UTF8
  if ($bad) { $bad.Line; Write-Host "Стоп. Отчёт: $rep"; exit 1 }
}
function Invoke-Render([string]$out, [string]$res, [int]$n, [string]$wb) {
  Write-Host "Рендер $out : $res, $n spp, WB $wb"
  $t0 = Get-Date
  $env:KALIT_RENDER = '1'; $env:KALIT_SPP = "$n"; $env:KALIT_RES = $res; $env:KALIT_EXPOSURE = $Expo; $env:KALIT_WB = $wb
  $env:KALIT_HIGHLIGHTS = '0.45'; $env:KALIT_CAMS = ''; $env:KALIT_OUT = $out; $env:KALIT_LIGHTS = $Lights
  Start-Kalit 'UnrealEditor.exe' @($up, '-nosplash')
  $env:KALIT_RENDER = $null
  $mat = Select-String -Path "$proj\Saved\Logs\KalitShowroom.log" -Pattern 'Failed to compile Material' -Encoding UTF8
  if ($mat) { $mat.Line | Select-Object -First 5; Write-Host 'Стоп: материал не скомпилировался.'; exit 1 }
  $k = @(Get-ChildItem "$proj\Saved\Renders\$out\*.png" -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -ge $t0 }).Count
  if ($k -lt 5) { Write-Host "Стоп: готово кадров $k из 5."; exit 1 }
}
if ($Stage -in 'all','build') { Test-Kalit; Invoke-Library; Invoke-Build }
if ($Stage -in 'all','preview') { foreach ($w in '5000','5600') { Invoke-Render "v7_preview_$w" '960x540' 48 $w } }
if ($Stage -in 'all','final') { Invoke-Render 'final_v7' '1920x1080' $Spp $WB }
Write-Host "Готово: $proj\Saved\Renders"
