@echo off
title JobsCheck Dashboard
color 0A
echo.
echo  =============================================
echo   JobsCheck Master Bot Dashboard
echo   http://localhost:8080
echo  =============================================
echo.
cd /d "%~dp0dashboard"
python app.py
pause
