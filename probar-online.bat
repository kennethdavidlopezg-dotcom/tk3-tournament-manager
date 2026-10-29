@echo off
rem Online test between two accounts: starts the app if it is not running, prepares a new
rem two-player tournament with its battle and opens one browser window per account, side by side.
setlocal
cd /d "%~dp0"

if not exist "backend\.venv\Scripts\python.exe" (
  echo Ejecuta antes iniciar.bat para preparar el proyecto.
  pause
  exit /b 1
)

netstat -ano | findstr /r /c:":8000 .*LISTENING" >nul || start "TK3 backend" /d "%~dp0backend" cmd /k ".venv\Scripts\python -m uvicorn app.main:app --port 8000"
netstat -ano | findstr /r /c:":4200 .*LISTENING" >nul || start "TK3 frontend" /d "%~dp0frontend" cmd /k "npm start"

echo Preparando las cuentas y el torneo de prueba...
set "BATALLA="
pushd backend
for /f "usebackq delims=" %%i in (`.venv\Scripts\python -m app.scripts.prueba_online`) do set "BATALLA=%%i"
popd
if not defined BATALLA (
  echo No se pudo preparar la prueba. Revisa backend\.env y la conexion con la base de datos.
  pause
  exit /b 1
)

echo Esperando a que arranquen el backend y el frontend...
:esperar
curl -s -f -o nul http://localhost:8000/docs && curl -s -f -o nul http://localhost:4200 && goto abrir
timeout /t 2 /nobreak >nul
goto esperar

:abrir
set "DESTINO=volver=/batallas/%BATALLA%"
reg query "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\msedge.exe" >nul 2>&1
if errorlevel 1 (
  rem Without Edge, two tabs of the default browser: each tab keeps its own session
  start "" "http://localhost:4200/login?email=zzprueba1@test.com&%DESTINO%"
  start "" "http://localhost:4200/login?email=zzprueba2@test.com&%DESTINO%"
) else (
  rem One Edge profile per account, so the two windows never share anything
  start "" msedge --user-data-dir="%TEMP%\tk3-prueba-1" --no-first-run --new-window --window-position=0,0 --window-size=960,1040 "http://localhost:4200/login?email=zzprueba1@test.com&%DESTINO%"
  start "" msedge --user-data-dir="%TEMP%\tk3-prueba-2" --no-first-run --new-window --window-position=960,0 --window-size=960,1040 "http://localhost:4200/login?email=zzprueba2@test.com&%DESTINO%"
)

echo.
echo Batalla %BATALLA% lista. En cada ventana entra con su cuenta y vas directo a la mesa:
echo   Jugador 1: zzprueba1@test.com
echo   Jugador 2: zzprueba2@test.com
echo   Contrasena de las dos: prueba-online
echo.
pause
