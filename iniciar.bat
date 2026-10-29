@echo off
rem Starts the TK3 Cruzada backend (FastAPI, port 8000) and frontend (Angular, port 4200).
setlocal
cd /d "%~dp0"

if not exist "backend\.env" (
  echo Falta backend\.env. Copia backend\.env.example y pon las credenciales de la base de datos.
  pause
  exit /b 1
)

if not exist "backend\.venv\Scripts\python.exe" (
  echo Creando el entorno virtual del backend...
  py -3 -m venv backend\.venv || goto :error
  backend\.venv\Scripts\python -m pip install -r backend\requirements.txt || goto :error
)

if not exist "frontend\node_modules" (
  echo Instalando dependencias del frontend...
  pushd frontend
  call npm install || (popd & goto :error)
  popd
)

start "TK3 backend" /d "%~dp0backend" cmd /k ".venv\Scripts\python -m uvicorn app.main:app --port 8000"
rem No live reload: an open tab would otherwise reload by itself whenever the server restarts
start "TK3 frontend" /d "%~dp0frontend" cmd /k "npm start -- --live-reload=false --hmr=false"

echo Esperando a que arranque el frontend...
timeout /t 15 /nobreak >nul
start "" http://localhost:4200
exit /b 0

:error
echo No se pudo preparar el proyecto.
pause
exit /b 1
