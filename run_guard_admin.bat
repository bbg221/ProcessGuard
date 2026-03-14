@echo off
chcp 65001 >nul
cd /d "%~dp0"

set PYTHON=py
where py >nul 2>&1
if errorlevel 1 set PYTHON=python

:: 请求管理员权限并运行守护程序
powershell -Command "Start-Process -FilePath '%PYTHON%' -ArgumentList 'process_guard.py' -Verb RunAs -WorkingDirectory '%~dp0' -Wait"
