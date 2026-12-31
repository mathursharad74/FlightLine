@echo off
"%~dp0..\..\FdmRuntime\python\python.exe" "%~dp0run_backup.py"
if errorlevel 1 pause
