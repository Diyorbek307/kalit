@echo off
rem Kalit: фото-кадры интерьера трассировкой пути. Картинки: KalitShowroom\Saved\Renders\interior
rem Сначала собери уровень интерьера: kalit_interior.py (см. UNREAL.md).
set KALIT_RENDER=1
if "%KALIT_SPP%"=="" set KALIT_SPP=256
if "%KALIT_RES%"=="" set KALIT_RES=1920x1080
if "%KALIT_EXPOSURE%"=="" set KALIT_EXPOSURE=0.5
if "%KALIT_WB%"=="" set KALIT_WB=5600
if "%KALIT_HIGHLIGHTS%"=="" set KALIT_HIGHLIGHTS=0.45
"C:\Users\USER\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" "C:\Users\USER\Documents\Unreal Projects\KalitShowroom\KalitShowroom.uproject" -nosplash
