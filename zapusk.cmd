@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Kalit
rem Сайт и живой Blender одной кнопкой. Закрыть всё: закройте оба окна.
powershell -NoProfile -Command "if (Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue) { exit 1 }"
if not errorlevel 1 start "Kalit: сайт" /min node server\server.mjs
timeout /t 3 /nobreak >nul
start "" "http://localhost:5173/"
echo Идёт работа. Не закрывайте это окно, пока показываете квартиру.
node server\live-blender.mjs
pause
