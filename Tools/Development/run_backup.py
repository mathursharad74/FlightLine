from pathlib import Path
import argparse, datetime, json, os, subprocess, sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from backup_source import atomic_json, read_json, snapshot

def main():
    p=argparse.ArgumentParser();p.add_argument('--automatic',action='store_true');a=p.parse_args()
    root=Path(__file__).resolve().parents[2];status=root/'Saved/DevelopmentStorage'
    try:
        if a.automatic and os.name=='nt':
            import ctypes
            api=ctypes.windll.kernel32
            api.GetCurrentProcess.restype=ctypes.c_void_p
            api.SetPriorityClass.argtypes=[ctypes.c_void_p,ctypes.c_ulong]
            if not api.SetPriorityClass(api.GetCurrentProcess(),0x4000):raise OSError('could not set background backup priority')
            check=subprocess.run(['powershell.exe','-NoProfile','-Command','if(Get-Process -Name Flightline -ErrorAction SilentlyContinue){exit 0}else{exit 1}'],creationflags=0x08000000,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=15)
            if check.returncode==0:
                atomic_json(status/'last-backup-attempt.json',{'skipped':'Flightline is running','time':datetime.datetime.now(datetime.timezone.utc).isoformat()});return
            if check.returncode!=1:raise RuntimeError('could not check gameplay state')
        cfg=read_json(root/'dev-settings.json')
        result=snapshot(root,cfg['backup_store'],cfg['backup_client'])
        atomic_json(status/'last-backup.json',{'ok':True,**result,'time':datetime.datetime.now(datetime.timezone.utc).isoformat()})
        print(json.dumps(result,indent=2))
    except Exception as e:
        atomic_json(status/'last-backup-error.json',{'ok':False,'time':datetime.datetime.now(datetime.timezone.utc).isoformat(),'error':str(e)})
        raise

if __name__=='__main__':main()
