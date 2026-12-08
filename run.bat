@echo off
cd /d "%~dp0"

if not exist ".venv" (
    echo [i] creating virtualenv
    python -m venv .venv
    call .venv\Scripts\activate.bat
    python -m pip install --upgrade pip
    pip install -r requirements.txt
) else (
    call .venv\Scripts\activate.bat
)

python fsociety_tool.py
pause
