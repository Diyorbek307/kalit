# Kalit v9: вся квартира (гостиная-кухня v8 + прихожая, ванная, спальня). У каждой комнаты свой уровень L_V9_<room>:
# в 6 ГБ видеопамяти вся квартира с мебелью не влезает, а двери закрыты — соседние комнаты в кадре не видны.
# Запуск: powershell -File kalit_v9.ps1 -Room bed -Stage build|preview|final [-Cams CAM_11_Bed] [-Expo 1.8] [-Spp 512] [-Out v9_x]
param([ValidateSet('living','bed','wet')][string]$Room='bed', [ValidateSet('build','preview','final')][string]$Stage='build',
      [string]$Cams='', [string]$Out='', [string]$WB='5600', [string]$Expo='1.8', [int]$Spp=512,
      [string]$Lights='Pendant=0.02,Lamp=0.05,SkyLight=4,Sun=14', [string]$Highlights='0.8')
$proj = 'C:\Users\USER\Documents\Unreal Projects\KalitShowroom'
$bin = 'C:\Users\USER\Epic Games\UE_5.8\Engine\Binaries\Win64\'
$up = "`"$proj\KalitShowroom.uproject`""
$env:KALIT_SLOTS = "$PSScriptRoot\furniture_slots_v8.json"
$env:KALIT_LIGHT = 'y3d'
$env:KALIT_V9 = '1'
$env:KALIT_V9_ROOM = $Room
$env:KALIT_LEVEL = "/Game/Interior/L_V9_$Room"
$env:KALIT_4K = 'herringbone_parquet,oak_veneer_01,white_stucco,long_white_tiles,granite_tile,terry_cloth,marble_01,rough_linen'
$roomCams = @{ living = 'CAM_01_Living,CAM_02_Kitchen,CAM_03_Window,CAM_04_SofaPortrait,CAM_05_DiningPortrait,CAM_06_KitchenDetail';
               bed = 'CAM_11_Bed,CAM_12_BedWindow,CAM_13_Nightstand';
               wet = 'CAM_21_Bath,CAM_22_Vanity,CAM_23_BathDetail,CAM_31_Hall,CAM_32_HallDoor,CAM_41_Switch' }
if (-not $Cams) { $Cams = $roomCams[$Room] }
if (-not $Out) { $Out = "v9_$Stage" }
function Start-Kalit([string]$exe, [string[]]$a, [scriptblock]$done = $null) {
  if (Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue) { Write-Host 'Unreal уже открыт - закрой его и запусти снова.'; exit 3 }
  Start-Sleep 20
  $p = Start-Process ($bin + $exe) -ArgumentList $a -PassThru
  $null = $p.Handle; $p.PriorityClass = 'BelowNormal'; Write-Host "PID $($p.Id)"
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
function Invoke-Build {
  Write-Host "Сборка v9, комната $Room ..."
  $rep = "$proj\Saved\kalit_interior_report.txt"; $t0 = Get-Date
  $env:KALIT_RENDER = $null; $env:KALIT_AUTO = '1'
  Start-Kalit 'UnrealEditor-Cmd.exe' @($up, "-ExecutePythonScript=`"$PSScriptRoot\kalit_interior.py`"", '-unattended', '-nosplash', '-nullrhi', "-abslog=`"$proj\Saved\Logs\kalit_v9_build_$Room.log`"")
  $env:KALIT_AUTO = $null
  if (-not (Test-Path $rep) -or (Get-Item $rep).LastWriteTime -lt $t0) { Write-Host 'Сборка не дошла до конца: нет свежего отчёта.'; exit 1 }
  Copy-Item $rep "$proj\Saved\kalit_v9_report_$Room.txt" -Force
  $bad = Select-String -Path $rep -Pattern 'ОШИБКА','НЕ импортировано','НЕТ МЕШЕЙ' -Encoding UTF8
  if ($bad) { $bad.Line; Write-Host "Стоп. Отчёт: $rep"; exit 1 }
}
function Invoke-Render([string]$out, [string]$res, [int]$n, [string]$ev, [string]$cams) {
  Write-Host "Рендер $out : $cams, $res, $n spp, WB $WB, EV $ev"
  $t0 = Get-Date
  $env:KALIT_RENDER = '1'; $env:KALIT_SPP = "$n"; $env:KALIT_RES = $res; $env:KALIT_EXPOSURE = $ev; $env:KALIT_WB = $WB
  $env:KALIT_HIGHLIGHTS = $Highlights; $env:KALIT_CAMS = $cams; $env:KALIT_OUT = $out; $env:KALIT_LIGHTS = $Lights
  $need = @($cams.Split(',')).Count
  $done = { @(Get-ChildItem "$proj\Saved\Renders\$out\*.png" -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -ge $t0 }).Count -ge $need }.GetNewClosure()
  Start-Kalit 'UnrealEditor.exe' @($up, '-nosplash') $done
  $env:KALIT_RENDER = $null
  $k = @(Get-ChildItem "$proj\Saved\Renders\$out\*.png" -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -ge $t0 }).Count
  if ($k -lt $need) { Write-Host "Стоп: готово кадров $k из $need."; exit 1 }
}
if ($Stage -eq 'build') { Invoke-Build }
if ($Stage -eq 'preview') { Invoke-Render $Out '960x540' 48 $Expo $Cams }
# чистовые: по одной камере на запуск (6 ГБ видеопамяти)
if ($Stage -eq 'final') { foreach ($c in $Cams.Split(',')) { Invoke-Render $Out '1920x1080' $Spp $Expo $c } }
Write-Host "done $Room $Stage"
