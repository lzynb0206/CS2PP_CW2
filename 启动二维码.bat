@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Create a Python 3.13.9 environment in this project directory:
  echo py -3.13 -m venv .venv
  echo .venv\Scripts\python.exe -m pip install -r requirements.txt
  pause
  exit /b 1
)
set "MPLCONFIGDIR=%CD%\.mplconfig"
".venv\Scripts\python.exe" main.py
if errorlevel 1 pause
