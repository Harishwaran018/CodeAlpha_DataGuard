@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv || goto fail
)
set "PYTHON_EXE=.venv\Scripts\python.exe"
"%PYTHON_EXE%" -c "import fastapi, uvicorn, psycopg; from pydantic import field_validator" 2>nul
if errorlevel 1 (
    "%PYTHON_EXE%" -m pip install -r requirements.txt || goto fail
)
if not exist "data\demo_records.db" (
    "%PYTHON_EXE%" scripts\seed_demo.py || goto fail
)
echo Open http://127.0.0.1:8001/dashboard after startup completes.
"%PYTHON_EXE%" -m uvicorn app.demo_main:app --port 8001
if errorlevel 1 goto fail
exit /b 0
:fail
pause
exit /b 1
