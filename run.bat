@echo off
REM Double-click this file to start CipherKeep.
REM %~dp0 is the folder this script lives in, so it works from anywhere.

python "%~dp0main.py" %*

if errorlevel 1 (
    echo.
    echo CipherKeep exited with an error. Press any key to close.
    pause >nul
)
