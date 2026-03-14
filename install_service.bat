@echo off
cd /d "%~dp0"

echo Installing ProcessGuard service...
echo Run this script as Administrator.
echo.

set PYTHON=python
where python >nul 2>&1
if errorlevel 1 set PYTHON=py

"%PYTHON%" -c "import win32serviceutil" 2>nul
if errorlevel 1 (
    echo Please install dependency: pip install pywin32
    pause
    exit /b 1
)

"%PYTHON%" process_guard_service.py --startup=auto install
if errorlevel 1 (
    echo Install failed. Run as Administrator.
    pause
    exit /b 1
)

echo.
echo Adding session helper to startup...
"%PYTHON%" install_session_helper.py
if errorlevel 1 (
    echo Session helper startup failed. Service will run but popup may not show.
) else (
    echo Session helper added to startup.
)

echo.
echo Service installed. You can:
echo   Start:  net start ProcessGuard
echo   Or run: start_service.bat
echo   Stop:   net stop ProcessGuard
echo   Remove: uninstall_service.bat
echo.
pause
