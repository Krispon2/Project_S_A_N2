@echo off
chcp 65001 >nul
cd /d "%~dp0"

start "Backend (FastAPI)" cmd /k "py -m uvicorn api_server:app --reload --port 8000"
start "Frontend (Vite)" cmd /k "cd /d front && npm run dev"