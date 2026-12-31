@echo off
powershell.exe -NoProfile -WindowStyle Hidden -File "%~dp0NUMIDIA-SETUP.ps1"
if errorlevel 1 pause
