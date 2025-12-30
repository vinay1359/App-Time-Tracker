@echo off
echo ========================================
echo   Time Tracker Pro - Complete Setup
echo ========================================
echo.

cd /d "%~dp0"

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found
    echo Please install Python 3.8+ from https://www.python.org/
    pause
    exit /b 1
)

REM Check .NET
cd frontend-wpf
dotnet --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: .NET 8.0 SDK not found
    echo Please install from: https://dotnet.microsoft.com/download/dotnet/8.0
    pause
    exit /b 1
)
cd ..

REM Setup Python backend
echo [1/3] Setting up Python backend...
if not exist "venv\" (
    python -m venv venv
)
call venv\Scripts\activate.bat
pip install -r requirements.txt

REM Build .NET frontend
echo.
echo [2/3] Building C# WPF frontend...
cd frontend-wpf
dotnet restore
dotnet build --configuration Release
cd ..

echo.
echo [3/3] Setup complete!
echo.
echo ========================================
echo   NEXT STEPS:
echo ========================================
echo   1. Run 'start-backend.bat' in one terminal
echo   2. Run 'start-frontend.bat' in another terminal
echo   3. Enjoy Time Tracker Pro!
echo.
pause
