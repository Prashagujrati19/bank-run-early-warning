@echo off
cd /d "%~dp0"
start "" http://localhost:8501
.venv\Scripts\python.exe -m streamlit run app\dashboard.py --server.port 8501
pause
