@echo off
rem Opens the LearnX window (backend/app/scripts/online_window.py). Double click this file.
setlocal
cd /d "%~dp0backend"
set "PY="
for %%D in ("%~dp0.venv" "%~dp0venv" "%~dp0backend\.venv" "%~dp0backend\venv" "%~dp0env" "%~dp0backend\env" "%~dp0..\.venv" "%~dp0..\venv") do if not defined PY if exist "%%~D\Scripts\python.exe" set "PY=%%~D\Scripts\python.exe"
if not defined PY set "PY=python"
"%PY%" -c "import tkinter, fastapi, uvicorn, sqlalchemy, edge_tts, pypdf, docx" 2>nul
if errorlevel 1 (
  echo Preparing LearnX. This is needed once and takes a few minutes...
  "%PY%" -m pip install -r requirements.txt
  if errorlevel 1 (
    echo.
    echo LearnX could not be prepared. Send a screenshot of this window.
    pause
    exit /b 1
  )
)
set "PYW=%PY:python.exe=pythonw.exe%"
if "%PY%"=="python" set "PYW=pythonw"
start "" "%PYW%" -m app.scripts.online_window
