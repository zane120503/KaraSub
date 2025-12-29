@echo off
REM Script để chạy KaraSub GUI trên Windows

echo ========================================
echo KaraSub GUI
echo ========================================
echo.

REM Kích hoạt virtual environment nếu có
if exist "venv\Scripts\activate.bat" (
    echo Activating virtual environment...
    call venv\Scripts\activate.bat
)

REM Chạy GUI
python gui.py

if errorlevel 1 (
    echo.
    echo ERROR: Khong the chay GUI!
    pause
)

