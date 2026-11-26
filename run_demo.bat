@echo off
cd /d "%~dp0"
if not exist .env copy .env.example .env >nul
pip install -r requirements.txt
start "" http://127.0.0.1:8000
python -m uvicorn app.main:app --port 8000
pause
