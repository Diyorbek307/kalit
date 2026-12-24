@echo off
rem Kalit v7: build, previews, final render. Stages: all, build, preview, final
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0kalit_v7_evening.ps1" %*
pause
