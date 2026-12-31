@echo off
start "Flightline Desktop" "%~dp0Flightline.exe" -nohmd -FlightlineDesktop -ExecCmds="r.VSync 1,t.MaxFPS 60"
