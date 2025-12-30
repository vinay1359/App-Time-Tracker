@echo off
echo ========================================
echo   Time Tracker Pro - WPF Frontend
echo ========================================
echo.

cd /d "%~dp0frontend-wpf"

REM Check if .NET is installed
dotnet --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: .NET 8.0 SDK not found
    echo Please install from: https://dotnet.microsoft.com/download/dotnet/8.0
    pause
    exit /b 1
)

echo Building application...
dotnet build --configuration Release

if errorlevel 1 (
    echo ERROR: Build failed
    pause
    exit /b 1
)

echo.
echo ========================================
echo   Launching Time Tracker Pro...
echo ========================================
echo.

dotnet run --configuration Release

pause
