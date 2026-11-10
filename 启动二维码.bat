@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Please create a Python 3.13.9 environment using README.md first.
  pause
  exit /b 1
)
set "MPLCONFIGDIR=%CD%\.mplconfig"
".venv\Scripts\python.exe" main.py
if errorlevel 1 pause
