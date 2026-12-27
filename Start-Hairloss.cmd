@echo off
cd /d "%~dp0"
echo Open http://127.0.0.1:5050 after startup
".venv\Scripts\python.exe" -m flask --app app run --host 127.0.0.1 --port 5050 --no-reload
if errorlevel 1 pause
