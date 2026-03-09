@echo off
echo Starting JANU AI...
python main.py
if %errorlevel% neq 0 (
    echo JANU AI crashed. Check the error above.
    pause
)
