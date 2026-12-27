@echo off
cd /d "%~dp0"
if not exist "%~dp0probar.ps1" (echo Primero extrae todo el .zip en una carpeta y abre este archivo desde ahi.& pause & exit /b 1)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0probar.ps1"
pause
