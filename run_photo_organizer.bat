@echo off
REM Photo Organizer Launcher for Windows

echo Starting Photo Organizer...
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo.
    echo Please install Python from https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH" during installation
    echo.
    pause
    exit /b 1
)

REM Check if Pillow is installed, install if needed
python -c "import PIL" >nul 2>&1
if errorlevel 1 (
    echo Installing required package (Pillow)...
    pip install Pillow --quiet
)

REM Run the application
python photo_organizer.py
