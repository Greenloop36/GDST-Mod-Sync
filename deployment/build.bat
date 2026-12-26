@echo off
cd /d "%~dp0"

REM configuration
set icon="./config/icon.png"
set name="PCP-Craft_Mod_Sync"
set app="../src/main.py"

REM setup
call ../.venv/Scripts/activate.bat

REM command
pyinstaller ^
    --windowed ^
    --onedir ^
    --noupx ^
    --clean ^
    --noconfirm ^
    --name %name% ^
    --icon %icon% ^
    --add-data "../src/internal/data;internal/data" ^
    --hidden-import=appdirs ^
    %app%

if errorlevel 1 (
    echo PyInstaller build failed.
    pause
    exit /b 1
)

REM build installer
iscc "build_installer.iss"