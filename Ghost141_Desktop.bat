@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
    echo Ghost-141 environment not found.
    pause
    exit /b 1
)
start "" ".venv\Scripts\pythonw.exe" "%~dp0launch_desktop.py"
