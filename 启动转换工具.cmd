@echo off
setlocal
cd /d "%~dp0"
set "DOCUMENT_CONVERTER_WORKER=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
python app.py
if errorlevel 1 pause
