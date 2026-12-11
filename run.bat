@echo off
rem Usage: run.bat --demo   |   run.bat orders.csv --notify
setlocal
cd /d "%~dp0"
set "PYTHONPATH=%CD%\src;%PYTHONPATH%"
python -m client_workflow %*
exit /b %ERRORLEVEL%
