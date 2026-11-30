@echo off
rem Double-click to update the voice-call tool (runs update.ps1; it asks before changing anything).
rem Everything is on ONE line on purpose: the update may replace this file while it runs, and cmd.exe reads a batch
rem file line by line, so nothing may be left to read after the update.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0update.ps1" & pause & exit /b
