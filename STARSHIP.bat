@echo off
setlocal
title DZ-STAR-IA - installation et lancement
cd /d "%~dp0"

echo.
echo  ============================================
echo   DZ-STAR-IA - installation complete Windows
echo   Tout s'installe DANS CE DOSSIER : %~dp0
echo  ============================================
echo.

if not exist "server\main.py" (
  echo [X] Extraire le depot complet audite avant lancement.
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo [X] Creer le venv et installer les dependances manuellement apres verification.
  exit /b 1
)
".venv\Scripts\python.exe" -m pip check
if errorlevel 1 exit /b 1
where ffmpeg >nul 2>nul
if errorlevel 1 echo [!] FFmpeg absent : export MP4 indisponible.
".venv\Scripts\python.exe" -m uvicorn server.main:app --host 127.0.0.1 --port 7891
