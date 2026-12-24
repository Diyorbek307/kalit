# Kalit v8: та же квартира, мебель и декор из сцены Y-3D там, где влезают (furniture_slots_v8.json), свет как в Y-3D:
# солнце 5800 K без атмосферы, небо HDR в SkyLight, баланс белого 5600 (подобран пробами). Сборка -> пробы -> чистовой рендер.
# Запуск: Kalit-вечер-v8.bat [all|build|preview|final] [-Expo 1.0] ; v7 не меняется (kalit_v7_evening.ps1).
param([ValidateSet('all','build','preview','final','test')][string]$Stage='all', [string]$Cams='', [string]$Out='v8_test', [string]$WB='5600', [string]$Expo='1.8', [int]$Spp=512, [string]$Lights='Pendant=0.02,Lamp=0.05,SkyLight=4,Sun=14', [string]$Highlights='0.8')
$proj = 'C:\Users\USER\Documents\Unreal Projects\KalitShowroom'
$bin = 'C:\Users\USER\Epic Games\UE_5.8\Engine\Binaries\Win64\'
$up = "`"$proj\KalitShowroom.uproject`""
$env:KALIT_SLOTS = "$PSScriptRoot\furniture_slots_v8.json"
$env:KALIT_LIGHT = 'y3d'
function Start-Kalit([string]$exe, [string[]]$a, [scriptblock]$done = $null) {
  if (Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue) { Write-Host 'Unreal уже открыт - закрой его и запусти снова.'; exit 3 }
  Start-Sleep 20   # прошлый экземпляр успевает отпустить кэш (DDC/Zen): запуск сразу после закрытия ронял редактор
  $p = Start-Process ($bin + $exe) -ArgumentList $a -PassThru
  $null = $p.Handle; $p.PriorityClass = 'BelowNormal'; Write-Host "PID $($p.Id)"
  # после сбоя видеокарты редактор иногда виснет с окном отчёта: если все кадры уже записаны, а процесс жив ещё 90 с — закрыть свой PID
  $ok = 0
  while (-not $p.WaitForExit(15000)) {
    if ($done -and (& $done)) { $ok++ } else { $ok = 0 }
    if ($ok -ge 6) {
      Write-Host "Кадры готовы, а Unreal не закрылся - закрываю PID $($p.Id)"
      Get-CimInstance Win32_Process -Filter "ParentProcessId=$($p.Id)" | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
      Stop-Process -Id $p.Id -Force; Start-Sleep 5; break
    }
  }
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
    Start-Kalit 'UnrealEditor-Cmd.exe' @($up, "-ExecutePythonScript=`"$PSScriptRoot\kalit_library.py`"", '-unattended', '-nosplash', '-nullrhi', "-abslog=`"$proj\Saved\Logs\kalit_v8_library.log`"")
    $env:KALIT_AUTO = $null; $env:KALIT_LIB_ONLY = $null
  }
  Test-Kalit '--library'
}
function Invoke-Build {
  Write-Host 'Сборка сцены v8...'
  $rep = "$proj\Saved\kalit_interior_report.txt"; $t0 = Get-Date
  $env:KALIT_RENDER = $null; $env:KALIT_AUTO = '1'
  Start-Kalit 'UnrealEditor-Cmd.exe' @($up, "-ExecutePythonScript=`"$PSScriptRoot\kalit_interior.py`"", '-unattended', '-nosplash', '-nullrhi', "-abslog=`"$proj\Saved\Logs\kalit_v8_build.log`"")
  $env:KALIT_AUTO = $null
  if (-not (Test-Path $rep) -or (Get-Item $rep).LastWriteTime -lt $t0) { Write-Host 'Сборка не дошла до конца: нет свежего отчёта.'; exit 1 }
  $bad = Select-String -Path $rep -Pattern 'ОШИБКА','НЕ импортировано','НЕТ МЕШЕЙ','нет в библиотеке' -Encoding UTF8
  if ($bad) { $bad.Line; Write-Host "Стоп. Отчёт: $rep"; exit 1 }
}
function Invoke-Render([string]$out, [string]$res, [int]$n, [string]$ev) {
  Write-Host "Рендер $out : $res, $n spp, WB $WB, EV $ev"
  $t0 = Get-Date
  $env:KALIT_RENDER = '1'; $env:KALIT_SPP = "$n"; $env:KALIT_RES = $res; $env:KALIT_EXPOSURE = $ev; $env:KALIT_WB = $WB
  $env:KALIT_HIGHLIGHTS = $Highlights; $env:KALIT_CAMS = $Cams; $env:KALIT_OUT = $out; $env:KALIT_LIGHTS = $Lights
  $need = if ($Cams) { @($Cams.Split(',')).Count } else { 5 }
  $done = { @(Get-ChildItem "$proj\Saved\Renders\$out\*.png" -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -ge $t0 }).Count -ge $need }.GetNewClosure()
  Start-Kalit 'UnrealEditor.exe' @($up, '-nosplash') $done
  $env:KALIT_RENDER = $null
  $mat = Select-String -Path "$proj\Saved\Logs\KalitShowroom.log" -Pattern 'Failed to compile Material' -Encoding UTF8
  if ($mat) { $mat.Line | Select-Object -First 5; Write-Host 'Стоп: материал не скомпилировался.'; exit 1 }
  $k = @(Get-ChildItem "$proj\Saved\Renders\$out\*.png" -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -ge $t0 }).Count
  $need = if ($Cams) { @($Cams.Split(',')).Count } else { 5 }
  if ($k -lt $need) { Write-Host "Стоп: готово кадров $k из $need."; exit 1 }
}
if ($Stage -in 'all','build') { Test-Kalit; Invoke-Library; Invoke-Build }
# свет подобран пробами 19.12 (v8_test_a…d): лампы 2800 K давали две трети света и янтарь — теперь только тёплый акцент,
# дневной свет сильнее (тюль его режет), WB 5600 при солнце 5800 K — нейтрально; пробы — одна экспозиция -Expo
if ($Stage -in 'all','preview') { Invoke-Render 'v8_preview' '960x540' 48 $Expo }
# test: быстрая проба на части камер без пересборки: -Stage test -Out имя -Cams CAM_01_Living,CAM_02_Kitchen -Lights Pendant=0 -WB 5600 -Expo 1.1
if ($Stage -eq 'test') { Invoke-Render $Out '960x540' 48 $Expo }
# чистовые: портреты 1440×1800 — каждый отдельным запуском (19.12 вместе с широкими кадрами видеопамять 6 ГБ переполнялась, сбой GPU)
if ($Stage -in 'all','final') {
  if ($Cams) { Invoke-Render 'final_v8' '1920x1080' $Spp $Expo }
  else { foreach ($g in 'CAM_01_Living,CAM_02_Kitchen,CAM_03_Window','CAM_04_SofaPortrait','CAM_05_DiningPortrait') { $Cams = $g; Invoke-Render 'final_v8' '1920x1080' $Spp $Expo } }
}
Write-Host "Готово: $proj\Saved\Renders"
