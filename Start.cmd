@echo off
cd /d "%~dp0"
docker compose up --build -d
if errorlevel 1 (
 echo Open Docker Desktop and wait for its engine to start. Then retry.
 pause
 exit /b 1
)
powershell -NoProfile -Command "for ($i=0;$i -lt 60;$i++){try{Invoke-RestMethod http://localhost:8000/api/state | Out-Null; Invoke-RestMethod http://localhost:3000/api/health | Out-Null; exit 0}catch{Start-Sleep 1}};exit 1"
if errorlevel 1 (
 docker compose ps
 echo Check docker compose logs for errors.
 pause
 exit /b 1
)
start "" "http://localhost:8000/"
start "" "http://localhost:3000/"
