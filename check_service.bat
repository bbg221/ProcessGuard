@echo off
cd /d "%~dp0"
echo ProcessGuard service status:
echo.
sc query ProcessGuard
echo.
echo STATE RUNNING = service is running. STATE STOPPED = run: net start ProcessGuard
echo To set auto-start: sc config ProcessGuard start= auto
echo Log: logs\guard.log
echo.
pause
