@echo off
set "SCRIPT_DIR=%~dp0"
timeout /t 5 /nobreak >nul

where pythonw.exe >nul 2>nul
if %errorlevel%==0 (
    start "" pythonw.exe "%SCRIPT_DIR%main.py"
) else (
    start "" python.exe "%SCRIPT_DIR%main.py"
)
