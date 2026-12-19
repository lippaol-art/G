@echo off
setlocal
cd /d "%~dp0"
title Freelander I (1999) L-Series - cyfrowy blizniak
echo Freelander I (1999) 2.0 L-Series - cyfrowy blizniak
echo Uruchamiam lokalny serwer (PowerShell, bez instalacji) i przegladarke...
echo Zamknij to okno, aby zatrzymac serwer.
echo.
rem "%~dp0." - kropka zapobiega problemowi z koncowym ukosnikiem w cudzyslowie
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0GAME\serve.ps1" -Root "%~dp0." -Port 8314
if errorlevel 1 (
  echo.
  echo Nie udalo sie uruchomic serwera PowerShell.
  echo Alternatywa: zainstalowany Python 3 - w tym folderze uruchom:  python serve.py
  pause
)
endlocal
