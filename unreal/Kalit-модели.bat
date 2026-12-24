@echo off
chcp 65001 >nul
rem Kalit: модели из assets-inbox (Telegram и др.) и из Fab — в Unreal. Отчёт: KalitShowroom\Saved\kalit_library_report.txt
cd /d "%~dp0"
python -I inbox_prepare.py
set KALIT_AUTO=1
"C:\Users\USER\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "C:\Users\USER\Documents\Unreal Projects\KalitShowroom\KalitShowroom.uproject" -ExecutePythonScript="%~dp0kalit_library.py" -unattended -nosplash -nullrhi
type "C:\Users\USER\Documents\Unreal Projects\KalitShowroom\Saved\kalit_library_report.txt"
pause
