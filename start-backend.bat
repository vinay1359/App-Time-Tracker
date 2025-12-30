@echo off
echo ========================================
echo   Time Tracker Pro - Backend Server
echo ========================================
echo.

cd /d "%~dp0"

REM Check if virtual environment exists
if not exist "venv\" (
    echo Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo ERROR: Failed to create virtual environment
        echo Please ensure Python 3.8+ is installed
        pause
        exit /b 1
    )
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Install/update dependencies
echo Checking dependencies...
pip install -r requirements.txt --quiet

REM Start the backend server
echo.
echo ========================================
echo   Starting FastAPI Server...
echo   API: http://127.0.0.1:8000
echo   Docs: http://127.0.0.1:8000/docs
echo ========================================
echo.
echo Press Ctrl+C to stop the server
echo.

python backend\api_server.py

pause
