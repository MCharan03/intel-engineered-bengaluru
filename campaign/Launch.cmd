@echo off
rem Operation Monsoon launcher.
rem Works from any working directory, from a path containing spaces, and
rem with quoted or unquoted arguments. The game directory is resolved from
rem this script's own location, never from the current directory.
setlocal EnableExtensions
set "GAME_DIR=%~dp0"
set "GAME_EXE=%GAME_DIR%runtime\python.exe"
set "GAME_MAIN=%GAME_DIR%main.py"

if not exist "%GAME_EXE%" goto no_runtime
if not exist "%GAME_MAIN%" goto no_main

rem Ask Windows for the integrated GPU (GpuPreference=1) for this runtime.
reg add "HKCU\Software\Microsoft\DirectX\UserGpuPreferences" /v "%GAME_DIR:~0,-1%runtime\python.exe" /t REG_SZ /d "GpuPreference=1;" /f >nul 2>nul

pushd "%GAME_DIR%"
"%GAME_EXE%" "%GAME_MAIN%" %*
set "CODE=%ERRORLEVEL%"
popd
if not "%CODE%"=="0" pause
exit /b %CODE%

:no_runtime
echo.
echo   Engineered Bengaluru: runtime not found.
echo   Expected: "%GAME_EXE%"
echo.
pause
exit /b 1

:no_main
echo.
echo   Engineered Bengaluru: main.py not found next to Launch.cmd.
echo   Expected: "%GAME_MAIN%"
echo.
pause
exit /b 1
