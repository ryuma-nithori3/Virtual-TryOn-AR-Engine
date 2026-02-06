@echo off
REM Virtual Try-On Quick Start Script

echo ========================================
echo   VIRTUAL TRY-ON SYSTEM - QUICK START
echo ========================================
echo.

cd /d "F:\virtual tryon project 2 from claude"

if not exist "venv\" (
    echo ERROR: Virtual environment not found!
    pause
    exit /b 1
)

echo [1/3] Activating virtual environment...
call venv\Scripts\activate.bat

echo [2/3] Checking dependencies...
python -c "import mediapipe, cv2, torch" 2>nul
if errorlevel 1 (
    echo Installing dependencies...
    pip install mediapipe opencv-python numpy torch torchvision
)

echo [3/3] Starting Virtual Try-On System...
echo.
echo ========================================
echo   CONTROLS:
echo   B = BASE   I = MID   O = OUTER
echo   1/2/3 = Clear layers
echo   M = Measurements   G = Selector
echo   S = Screenshot     Q = Quit
echo ========================================
echo.

REM Run the MAIN system (not the recommender demo)
python main_multi_layer.py

echo.
echo Session ended.
pause