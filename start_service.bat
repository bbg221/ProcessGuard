@echo off
cd /d "%~dp0"
echo Starting ProcessGuard service...
net start ProcessGuard
if errorlevel 1 (
    echo Start failed. Run install_service.bat as Administrator first.
)
pause
