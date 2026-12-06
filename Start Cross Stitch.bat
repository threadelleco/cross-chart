@echo off
rem Double-click to start Threadelle and open the Cross Stitch page.
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\start-cross-stitch.ps1"
