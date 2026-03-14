@echo off
cd /d "%~dp0"
set PYTHON=python
where pythonw >nul 2>&1 && set PYTHON=pythonw
where python >nul 2>&1 || set PYTHON=py
start "" "%PYTHON%" session_helper.py
echo Session helper started. Popup will show when a process is blocked.
timeout /t 2 >nul
