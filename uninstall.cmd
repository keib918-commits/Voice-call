@echo off
rem Double-click to remove the voice-call tool (runs uninstall.ps1; it asks before every step).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0uninstall.ps1"
pause
