@echo off
chcp 65001 >nul 2>&1
title Emotion Detector
echo Starting Real-Time Emotion ^& Credibility Analyzer...
echo Hotkey: Ctrl+Shift+Space = Select region
echo.

cd /d "%~dp0"

if not exist "venv\Scripts\python.exe" (
    echo [ERROR] Virtual environment not found!
    echo         Run setup.bat first
    pause
    exit /b 1
)

set PYTHONIOENCODING=utf-8
venv\Scripts\python.exe -X utf8 main.py %*

if errorlevel 1 (
    echo.
    echo [ERROR] Application crashed. Check the error above.
    pause
)
