@echo off
setlocal
echo ========================================================
echo Starting WanderAgent AI (Backend + Frontend)
echo ========================================================

cd /d "%~dp0"

echo [1/2] Starting Flask Backend on port 5000...
if exist "%~dp0backend\venv\Scripts\python.exe" (
    start "WanderAgent Backend (Flask)" cmd /k "cd /d "%~dp0backend" && "%~dp0backend\venv\Scripts\python.exe" app.py"
) else (
    start "WanderAgent Backend (Flask)" cmd /k "cd /d "%~dp0backend" && python app.py"
)

echo [2/2] Starting Vite Frontend on port 5173...
start "WanderAgent Frontend (Vite)" cmd /k "cd /d "%~dp0frontend" && npm run dev"

echo.
echo ========================================================
echo Services launched in separate terminal windows.
echo - Backend API:  http://127.0.0.1:5000
echo - Frontend UI:  http://localhost:5173
echo.
echo Keep the opened windows running while using WanderAgent AI.
echo ========================================================
