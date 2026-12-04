@echo off
title JobsCheck Remote Bot Starter
color 0A

echo =================================================
echo        JOBSCHECK MASTER BOT CONTROLLER
echo =================================================
echo.
echo Starting the internal server...
START "JobsCheck Server" cmd /k "python app.py"

echo Waiting for server to initialize...
timeout /t 3 /nobreak > NUL

echo.
echo =================================================
echo      YOUR PUBLIC MOBILE LINK IS GENERATING!
echo =================================================
echo.
echo PLEASE WAIT... Look for the link ending in ".trycloudflare.com"
echo Copy that link and open it in your Mobile Browser.
echo.
echo DO NOT CLOSE THIS WINDOW while using the bots!
echo =================================================
echo.

cloudflared.exe tunnel --url http://127.0.0.1:8000
