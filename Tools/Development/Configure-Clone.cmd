@echo off
"%~dp0..\..\FdmRuntime\python\python.exe" "%~dp0configure_clone.py" %*
if errorlevel 1 pause
