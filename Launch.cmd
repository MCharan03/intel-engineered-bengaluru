@echo off
cd /d "%~dp0"
reg add "HKCU\Software\Microsoft\DirectX\UserGpuPreferences" /v "%~dp0runtime\python.exe" /t REG_SZ /d "GpuPreference=1;" /f >nul
runtime\python.exe main.py %*
if errorlevel 1 pause
