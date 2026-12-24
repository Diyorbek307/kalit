# Kalit: тест реализма на сцене Y-3D (Fab) в отдельном проекте KalitFabY3D. Kalit.umap и v7 не трогает.
#   powershell -File y3d_run.ps1 -Stage build|preview|final [-WB 6000] [-Expo 0.5] [-Spp 512] [-Lights "Sun=8"] [-Cams Y3D_CAM_2]
param([ValidateSet('build','preview','final')][string]$Stage='build', [string]$WB='6000', [string]$Expo='0.5', [int]$Spp=0,
      [string]$Lights='', [string]$Cams='', [string]$Out='', [string]$Highlights='0.5')
$proj = 'C:\Users\USER\Documents\Unreal Projects\KalitFabY3D'
$bin = 'C:\Users\USER\Epic Games\UE_5.8\Engine\Binaries\Win64\'
$up = "`"$proj\KalitFabY3D.uproject`""
function Start-Kalit([string]$exe, [string[]]$a) {
  if (Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue) { Write-Host 'Unreal уже открыт - закрой его и запусти снова.'; exit 3 }
  Start-Sleep 20   # прошлый экземпляр успевает отпустить кэш (DDC/Zen): запуск сразу после закрытия ронял редактор
  $p = Start-Process ($bin + $exe) -ArgumentList $a -PassThru
  $null = $p.Handle; $p.PriorityClass = 'BelowNormal'; Write-Host "PID $($p.Id)"; $p.WaitForExit()
}
if ($Stage -eq 'build') {
  $rep = "$proj\Saved\y3d_report.txt"; $t0 = Get-Date
  Start-Kalit 'UnrealEditor-Cmd.exe' @($up, "-ExecutePythonScript=`"$PSScriptRoot\y3d_build.py`"", '-unattended', '-nosplash', '-nullrhi', "-abslog=`"$proj\Saved\Logs\y3d_build.log`"")
  if (-not (Test-Path $rep) -or (Get-Item $rep).LastWriteTime -lt $t0) { Write-Host 'Сборка не дошла до конца: нет свежего отчёта.'; exit 1 }
  Get-Content $rep -Encoding UTF8
  if (Select-String -Path $rep -Pattern 'ОШИБКА' -Encoding UTF8) { exit 1 }
  exit 0
}
$res = if ($Stage -eq 'final') { '1920x1080' } else { '960x540' }
$n = if ($Spp -gt 0) { $Spp } elseif ($Stage -eq 'final') { 512 } else { 48 }
if (-not $Out) { $Out = if ($Stage -eq 'final') { 'y3d_final' } else { "y3d_preview_$WB" } }
Write-Host "Рендер $Out : $res, $n spp, WB $WB, EV $Expo"
$t0 = Get-Date
$env:Y3D_RENDER = '1'; $env:KALIT_SPP = "$n"; $env:KALIT_RES = $res; $env:KALIT_EXPOSURE = $Expo; $env:KALIT_WB = $WB
$env:KALIT_HIGHLIGHTS = $Highlights; $env:KALIT_CAMS = $Cams; $env:KALIT_OUT = $Out; $env:KALIT_LIGHTS = $Lights
Start-Kalit 'UnrealEditor.exe' @($up, '-nosplash')
$env:Y3D_RENDER = $null
Get-Content "$proj\Saved\kalit_render_report.txt" -Encoding UTF8 -ErrorAction SilentlyContinue
$mat = Select-String -Path "$proj\Saved\Logs\KalitFabY3D.log" -Pattern 'Failed to compile Material' -Encoding UTF8
if ($mat) { $mat.Line | Select-Object -First 5; Write-Host 'Внимание: материал не скомпилировался.' }
$k = @(Get-ChildItem "$proj\Saved\Renders\$Out\*.png" -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -ge $t0 }).Count
Write-Host "Готово кадров: $k -> $proj\Saved\Renders\$Out"
if ($k -lt 1) { exit 1 }
