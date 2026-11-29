@echo off
setlocal
cd /d "%~dp0"
where python >nul 2>nul || (echo Python not found. Install Python 3.10+ and add it to PATH. & pause & exit /b 1)
where npm >nul 2>nul || (echo npm not found. Install Node.js 20+. & pause & exit /b 1)
if not exist "backend\.venv\Scripts\python.exe" python -m venv backend\.venv
if errorlevel 1 (echo Failed to create Python environment. & pause & exit /b 1)
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
if errorlevel 1 (echo Python dependency installation failed. & pause & exit /b 1)
cd frontend
call npm install --no-audit --no-fund
if errorlevel 1 (echo Frontend dependency installation failed. & pause & exit /b 1)
cd ..
start "Fleetly API" /D "%~dp0backend" cmd /k ".venv\Scripts\python.exe app.py"
start "Fleetly Web" /D "%~dp0frontend" cmd /k "npm run dev"
echo Starting Fleetly. Open http://localhost:5173
start http://localhost:5173
endlocal
