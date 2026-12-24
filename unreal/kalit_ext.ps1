# Kalit ext_v2: экстерьер «как у студий» на КОПИИ уровня (/Game/Kalit/Kalit_ExtV2; Kalit.umap не меняется).
# Стадии: before (копия как есть + камеры, кадры «до»), build (копия + все улучшения), preview, final, crop.
# Запуск: powershell -File kalit_ext.ps1 -Stage before|build|preview|final [-Expo 0] [-WB 5600]
param([ValidateSet('before','build','preview','final')][string]$Stage='build', [string]$WB='5600', [string]$Expo='-0.7', [int]$Spp=384,
      [string]$Cams='', [string]$Out='', [string]$SkyAngle='246.4', [string]$Sun='9', [string]$Sky='1.8', [string]$SunPitch='-35', [string]$SunYaw='-120', [string]$Probe='1', [ValidateSet('day','eve')][string]$Mode='day')
$proj = 'C:\Users\USER\Documents\Unreal Projects\KalitShowroom'
$bin = 'C:\Users\USER\Epic Games\UE_5.8\Engine\Binaries\Win64\'
$up = "`"$proj\KalitShowroom.uproject`""
function Start-Kalit([string]$exe, [string[]]$a, [scriptblock]$done = $null) {
  if (Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue) { Write-Host 'Unreal уже открыт - закрой его и запусти снова.'; exit 3 }
  Start-Sleep 20   # прошлый экземпляр успевает отпустить кэш: запуск сразу после закрытия ронял редактор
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
function Invoke-Build([string]$st) {
  Write-Host "Сборка копии уровня ($st)..."
  $rep = "$proj\Saved\kalit_ext_report.txt"; $t0 = Get-Date
  $env:KALIT_RENDER = $null; $env:KALIT_AUTO = '1'; $env:KALIT_EXT_STAGE = $st
  $env:KALIT_EXT_SKY_ANGLE = $SkyAngle; $env:KALIT_EXT_SUN = $Sun; $env:KALIT_EXT_SKY = $Sky; $env:KALIT_EXT_SUN_PITCH = $SunPitch
  $env:KALIT_EXT_SUN_YAW = $SunYaw; $env:KALIT_EXT_PROBE = $Probe
  # 22.12: день — kloofendal (солнце HDR на курсе 60° при SkyAngle −108, свет yaw −120 туда же); вечер — belfast_sunset того же курса
  if ($Mode -eq 'eve') {
    $env:KALIT_EXT_SKYFILE = 'T_Ext_SkyEve.hdr'; $env:KALIT_EXT_SUN = '1.2'; $env:KALIT_EXT_SUN_T = '2400'; $env:KALIT_EXT_SUN_PITCH = '-3'
    $env:KALIT_EXT_LIT = '0.32'; $env:KALIT_EXT_GLOW = '5'; $env:KALIT_EXT_LAMPS = '1'
  } else {
    $env:KALIT_EXT_SKYFILE = 'T_Ext_SkyDay.hdr'; $env:KALIT_EXT_SUN_T = $null; $env:KALIT_EXT_LIT = $null; $env:KALIT_EXT_GLOW = $null; $env:KALIT_EXT_LAMPS = $null
  }
  Start-Kalit 'UnrealEditor-Cmd.exe' @($up, "-ExecutePythonScript=`"$PSScriptRoot\kalit_exterior.py`"", '-unattended', '-nosplash', '-nullrhi', "-abslog=`"$proj\Saved\Logs\kalit_ext_build.log`"")
  $env:KALIT_AUTO = $null
  if (-not (Test-Path $rep) -or (Get-Item $rep).LastWriteTime -lt $t0) { Write-Host 'Сборка не дошла до конца: нет свежего отчёта.'; exit 1 }
  Get-Content $rep -Encoding UTF8 | Out-Host
  if (Select-String -Path $rep -Pattern 'ОШИБКА' -Encoding UTF8) { Write-Host "Стоп. Отчёт: $rep"; exit 1 }
}
function Invoke-Render([string]$out, [string]$res, [int]$n, [string]$ev, [string]$wb) {
  Write-Host "Рендер $out : $res, $n spp, WB $wb, EV $ev"
  $t0 = Get-Date
  $env:KALIT_RENDER = '1'; $env:KALIT_LEVEL = '/Game/Kalit/Kalit_ExtV2'; $env:KALIT_SPP = "$n"; $env:KALIT_RES = $res
  $env:KALIT_EXPOSURE = $ev; $env:KALIT_WB = $wb; $env:KALIT_HIGHLIGHTS = '0.8'; $env:KALIT_CAMS = $Cams; $env:KALIT_OUT = $out; $env:KALIT_LIGHTS = ''
  # UE 5.7+: HDR-небо SkyLight видно фоном только так (3 — только небо, без видимых ламп); иначе фон чёрный (проба 22.12)
  $env:KALIT_CVARS = if ($wb -eq '6500') { '' } else { $(if ($env:KALIT_VL) { "r.PathTracing.VisibleLights=$env:KALIT_VL" } else { 'r.PathTracing.VisibleLights=1' }) }
  $need = if ($Cams) { @($Cams.Split(',')).Count } else { 1 }
  $done = { @(Get-ChildItem "$proj\Saved\Renders\$out\*.png" -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -ge $t0 -and $_.Name -notlike '*_16x9*' }).Count -ge $need }.GetNewClosure()
  if (-not $Cams) { $done = $null }
  Start-Kalit 'UnrealEditor.exe' @($up, '-nosplash') $done
  $env:KALIT_RENDER = $null; $env:KALIT_LEVEL = $null
  $mat = Select-String -Path "$proj\Saved\Logs\KalitShowroom.log" -Pattern 'Failed to compile Material' -Encoding UTF8
  if ($mat) { $mat.Line | Select-Object -First 5; Write-Host 'Стоп: материал не скомпилировался.'; exit 1 }
  $k = @(Get-ChildItem "$proj\Saved\Renders\$out\*.png" -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -ge $t0 -and $_.Name -notlike '*_16x9*' }).Count
  Write-Host "кадров: $k"
  if ($k -lt 1) { Write-Host 'Стоп: кадров нет.'; exit 1 }
  & python -I "$PSScriptRoot\ext_crop.py" "$proj\Saved\Renders\$out" "$proj\Saved\kalit_ext_cams.json" | Out-Host
}
if ($Stage -eq 'before') {
  Invoke-Build 'before'
  $o = if ($Out) { $Out } else { 'ext_before' }
  $list = if ($Cams) { $Cams.Split(',') } else { 'EXT_01_Street','EXT_02_Corner','EXT_03_Yard','EXT_04_Entrance','EXT_05_Aerial' }
  foreach ($c in $list) { $Cams = $c; Invoke-Render $o '1920x1620' $Spp '0' '6500' }
}
if ($Stage -eq 'build') { Invoke-Build 'after' }
# 22.12 (разбор напарника): EXT_02 и EXT_03 — солнце −53 и небо 179,4 (небо = 126,4 − курс), остальные — как в сборке (−120 / 246,4)
$alt = @('EXT_02_Corner','EXT_03_Yard')
function Set-Sun([string]$cam) {
  if ($Mode -eq 'day' -and $alt -contains $cam) { $env:KALIT_SUN_YAW = '-53'; $env:KALIT_SKY_ANGLE = '179.4' } else { $env:KALIT_SUN_YAW = $null; $env:KALIT_SKY_ANGLE = $null }
}
if ($Stage -eq 'preview') {
  $o = if ($Out) { $Out } else { 'ext_preview' }
  $list = if ($Cams) { $Cams.Split(',') } else { 'EXT_01_Street','EXT_02_Corner','EXT_03_Yard','EXT_04_Entrance','EXT_05_Aerial' }
  $g1 = @($list | Where-Object { $alt -notcontains $_ }); $g2 = @($list | Where-Object { $alt -contains $_ })
  foreach ($g in @($g1, $g2)) { if ($g.Count) { $Cams = $g -join ','; Set-Sun $g[0]; Invoke-Render $o '960x810' 64 $Expo $WB } }
}
# чистовые — каждая камера отдельным запуском (видеопамяти 6 ГБ на всё сразу может не хватить)
if ($Stage -eq 'final') {
  $o = if ($Out) { $Out } else { 'ext_final' }
  $list = if ($Cams) { $Cams.Split(',') } else { 'EXT_01_Street','EXT_02_Corner','EXT_03_Yard','EXT_04_Entrance','EXT_05_Aerial' }
  foreach ($c in $list) { $Cams = $c; Set-Sun $c; Invoke-Render $o '1920x1620' $Spp $Expo $WB }
}
Write-Host "Готово: $proj\Saved\Renders"
