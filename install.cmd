@echo off
rem Double-click to install the voice-call tool (runs install.ps1 without changing the PC's script policy).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1"
pause
