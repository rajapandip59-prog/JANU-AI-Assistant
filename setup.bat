@echo off
echo ============================================
echo   JANU AI — Setup Script
echo ============================================
echo.

REM Install Python packages
echo [1/3] Installing Python dependencies...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo ERROR: pip install failed. Make sure Python is installed!
    pause
    exit /b 1
)

echo.
echo [2/3] Seeding database (data.xlsx + janu.db)...
python seed_data.py
if %errorlevel% neq 0 (
    echo ERROR: seed_data.py failed!
    pause
    exit /b 1
)

echo.
echo [3/3] Setup complete!
echo.
echo ============================================
echo   Run JANU AI with:   python main.py
echo   Or build .exe with: pyinstaller build.spec
echo ============================================
echo.
pause
