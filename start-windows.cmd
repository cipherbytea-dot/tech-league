@echo off
setlocal
chcp 65001 >nul
set "ROOT=%~dp0"
set "SCRIPT=%ROOT%scripts\windows\start.ps1"
if not exist "%SCRIPT%" (
  echo Skrip tidak ditemukan: "%SCRIPT%"
  if not "%TELISIK_NO_PAUSE%"=="1" pause
  exit /b 1
)
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT%" %*
set "CODE=%ERRORLEVEL%"
if not "%CODE%"=="0" (
  echo.
  echo Telisik gagal dijalankan. Baca pesan di atas.
  if not "%TELISIK_NO_PAUSE%"=="1" pause
)
exit /b %CODE%
