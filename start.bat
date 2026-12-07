@echo off
cd /d "%~dp0"
python -m pip install -r requirements.txt || exit /b 1
cd frontend
call npm install || exit /b 1
call npm run build || exit /b 1
cd ..
start "Superstore" http://127.0.0.1:5000
python backend/app.py
