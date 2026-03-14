@echo off
cd /d "%~dp0"

echo Uninstalling ProcessGuard service...
echo Run as Administrator.
echo.

set PYTHON=python
where python >nul 2>&1
if errorlevel 1 set PYTHON=py

net stop ProcessGuard 2>nul

echo Removing session helper from startup...
"%PYTHON%" uninstall_session_helper.py

"%PYTHON%" process_guard_service.py remove
if errorlevel 1 (
    echo Uninstall failed. Run as Administrator.
    pause
    exit /b 1
)

echo Service removed. Session helper startup removed.
pause
