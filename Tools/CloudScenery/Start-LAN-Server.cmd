@echo off
"%~dp0..\..\WindowsBuild-Cloud\Flightline\FdmRuntime\python\python.exe" "%~dp0manage_lan.py" start
if errorlevel 1 pause
