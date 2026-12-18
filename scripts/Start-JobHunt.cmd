@echo off
setlocal
set "SCRIPT=%TEMP%\Start-JobHunt.ps1"
powershell -NoProfile -ExecutionPolicy Bypass -Command "Invoke-WebRequest -Uri 'https://raw.githubusercontent.com/datamind-jeffj/job-hunt-kit/main/scripts/Start-JobHunt.ps1' -OutFile '%SCRIPT%' -UseBasicParsing"
if errorlevel 1 exit /b 1
powershell -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT%"
exit /b %ERRORLEVEL%
