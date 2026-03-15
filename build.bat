@echo off
cd /d "%~dp0"
echo Building ProcessGuard exe package...
echo Need: pip install pyinstaller
python -m PyInstaller ProcessGuard.spec
if errorlevel 1 (
    echo Build failed.
    pause
    exit /b 1
)
echo.
echo Build OK. See dist\ProcessGuard\
echo Copy the whole folder to use; run ProcessGuardService.exe as admin (no args needed) to install service.
pause
