"""Register only a limited, current-user backup task. No credentials saved."""
from pathlib import Path
import base64, os, subprocess

def quote(text):return "'"+str(text).replace("'","''")+"'"

def install(root):
    root=Path(root).resolve();python=root/'FdmRuntime/python/pythonw.exe';script=root/'Tools/Development/run_backup.py'
    if not python.is_file():raise FileNotFoundError('bundled windowless Python is required for the background task')
    args='"'+str(script)+'" --automatic'
    command="""
$ErrorActionPreference='Stop'
$python=PYTHON
$arguments=ARGUMENTS
$identity=[Security.Principal.WindowsIdentity]::GetCurrent().Name
$name='Flightline-Authoring-Backup'
$existing=Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
if($existing -and ($existing.Description -ne 'Flightline authoring backup v1' -or $existing.Actions.Execute -ne $python -or $existing.Actions.Arguments -ne $arguments)){throw 'An existing backup task belongs to a different workspace; no task replaced'}
$action=New-ScheduledTaskAction -Execute $python -Argument $arguments
$trigger=New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(5) -RepetitionInterval (New-TimeSpan -Minutes 5)
$principal=New-ScheduledTaskPrincipal -UserId $identity -LogonType Interactive -RunLevel Limited
$settings=New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 15) -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Description 'Flightline authoring backup v1' -Force -ErrorAction Stop|Out-Null
$verified=Get-ScheduledTask -TaskName $name -ErrorAction Stop
if($verified.Actions.Execute -ne $python -or $verified.Actions.Arguments -ne $arguments){throw 'Task readback mismatch'}
""".replace('PYTHON',quote(python)).replace('ARGUMENTS',quote(args))
    encoded=base64.b64encode(command.encode('utf-16le')).decode('ascii')
    exe=Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
    subprocess.run([str(exe),'-NoProfile','-EncodedCommand',encoded],check=True,creationflags=0x08000000,timeout=45)
