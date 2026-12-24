@echo off
setlocal
cd /d "%~dp0"
title BlinkVeil - Local video editor
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
if exist "local-install.flag" if exist "..\..\work\runtime\Scripts\python.exe" (
  "..\..\work\runtime\Scripts\python.exe" launch.py
  goto :done
)
if not exist ".venv\Scripts\python.exe" (
  echo Creating the local Python environment...
  py -3.11 -m venv .venv
  if errorlevel 1 (
    echo Install Python 3.11 for Windows from python.org with the Python Launcher enabled.
    pause
    exit /b 1
  )
)
if not exist ".venv\blinkveil-ready" (
  echo Installing dependencies. An internet connection is needed for the first run.
  ".venv\Scripts\python.exe" -m pip install --disable-pip-version-check --only-binary=:all: -r requirements.txt
  if errorlevel 1 (
    echo Installation did not finish. Check your connection and try again.
    pause
    exit /b 1
  )
  echo ready >.venv\blinkveil-ready
)
".venv\Scripts\python.exe" launch.py
:done
if errorlevel 1 pause
