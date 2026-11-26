@echo off
rem Chay demo voi model cuc bo qua Ollama (mien phi, khong can API key).
rem Can cai Ollama (https://ollama.com) va chay: ollama pull qwen2.5:7b
cd /d "%~dp0"
where ollama >NUL 2>NUL
if errorlevel 1 (
  echo Chua cai Ollama. Tai tai https://ollama.com/download
  pause
  exit /b 1
)
set LLM_PROVIDER=ollama
pip install -r requirements.txt
start "" http://127.0.0.1:8000
python -m uvicorn app.main:app --port 8000
pause
