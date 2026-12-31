@echo off
"%~dp0..\..\FdmRuntime\python\python.exe" "%~dp0dev_workflow.py" play %*
if errorlevel 1 pause
