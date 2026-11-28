@echo off
setlocal
title Shivam Solar Dashboard
cd /d "%~dp0shivam-dashboard"

where python >nul 2>nul
if errorlevel 1 (
  echo.
  echo Python is not installed or not on PATH.
  echo Install Python 3 from https://www.python.org/downloads/ and try again.
  echo You can still open index.html directly, but database sync will be off.
  echo.
  pause
  exit /b 1
)

python -c "import flask" >nul 2>nul
if errorlevel 1 (
  echo Installing Flask, please wait...
  python -m pip install -r requirements.txt
)

echo.
echo Starting new dashboard project at http://localhost:8001/login
echo Browser apne aap khulega - agar na khule to ye link khol lena.
echo.
echo IMPORTANT: Ye window band mat karna, server isi window mein chalta hai.
echo.

python server.py

pause
