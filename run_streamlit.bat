@echo off
echo Starting JANU AI Streamlit Web UI...
streamlit run app_streamlit.py
if %errorlevel% neq 0 (
    echo JANU AI Streamlit failed to start.
    pause
)
