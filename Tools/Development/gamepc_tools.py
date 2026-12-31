"""Locate local build tools without changing machine installation or PATH."""
from pathlib import Path
import json,os,shutil,subprocess

def find_git():
    direct=shutil.which('git')
    if direct:return direct
    if os.name=='nt':
        command="@(Get-AppxPackage -Name 'OpenAI.CodexPrimaryRuntime*' | ForEach-Object {Join-Path $_.InstallLocation 'dependencies/native/git/cmd/git.exe'} | Where-Object {Test-Path -LiteralPath $_}) | ConvertTo-Json -Compress"
        result=subprocess.run(['powershell.exe','-NoProfile','-Command',command],capture_output=True,text=True,creationflags=0x08000000,timeout=30)
        if result.returncode==0 and result.stdout.strip():
            paths=json.loads(result.stdout);paths=[paths] if isinstance(paths,str) else paths
            for p in reversed(paths):
                if Path(p).is_file():return p
    raise FileNotFoundError('Git was not found. Run this task inside Codex, or install Git for Windows before cloning.')

def preflight(root,engine):
    cpp=None;sdk=None
    if os.name=='nt':
        vswhere=Path(os.environ.get('ProgramFiles(x86)','C:/Program Files (x86)'))/'Microsoft Visual Studio/Installer/vswhere.exe'
        if vswhere.is_file():
            result=subprocess.run([str(vswhere),'-latest','-products','*','-version','[17.0,18.0)','-requires','Microsoft.VisualStudio.Component.VC.Tools.x86.x64','-property','installationPath'],capture_output=True,text=True,creationflags=0x08000000,timeout=30)
            if result.returncode==0:cpp=result.stdout.strip() or None
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'SOFTWARE\Microsoft\Windows Kits\Installed Roots') as key:kits=Path(winreg.QueryValueEx(key,'KitsRoot10')[0])
            candidates=[p for p in (kits/'Include').glob('10.*') if (p/'um/Windows.h').is_file() and (p/'ucrt/stdio.h').is_file()]
            if candidates:sdk=str(sorted(candidates)[-1])
        except OSError:pass
    return {'engine_root':engine,'visual_studio_2022_cpp':cpp,'windows_sdk':sdk,'build_prerequisites_detected':bool(engine and cpp and sdk),'free_disk_bytes':shutil.disk_usage(root).free,'note':'Detection is not a successful compile; Unreal/C++ tools and build intermediates are outside the5GB game runtime limit.'}
