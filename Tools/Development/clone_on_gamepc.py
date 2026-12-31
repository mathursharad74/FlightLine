"""One-time clone/configure helper, runnable from the authenticated source share."""
from pathlib import Path
import argparse,os,socket,subprocess,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from gamepc_tools import find_git

URL='https://github.com/mathursharad74/FlightLine.git'

def clone(destination):
    destination=Path(destination).absolute()
    if str(destination).startswith('\\\\'):raise ValueError('choose a local SSD folder for development')
    git=find_git();env=os.environ.copy();env['PATH']=str(Path(git).parent)+os.pathsep+env.get('PATH','')
    if destination.exists() and any(destination.iterdir()):
        origin=subprocess.check_output([git,'-C',str(destination),'remote','get-url','origin'],text=True,env=env).strip().lower().removesuffix('.git')
        if origin!=URL.lower().removesuffix('.git'):raise ValueError('existing folder is not this FlightLine clone; no files replaced')
        changes=subprocess.check_output([git,'-C',str(destination),'status','--porcelain'],env=env)
        if changes.strip():raise ValueError('existing clone has local edits; preserve them and ask Codex to review before updating')
        subprocess.run([git,'-C',str(destination),'pull','--ff-only'],check=True,env=env)
    else:
        destination.parent.mkdir(parents=True,exist_ok=True)
        subprocess.run([git,'clone',URL,str(destination)],check=True,env=env)
    script=destination/'Tools/Development/configure_clone.py';python=destination/'FdmRuntime/python/python.exe'
    if not script.is_file() or not python.is_file():raise ValueError('clone is missing the current configuration helper/runtime')
    print('Cloned locally. Connecting the source/scenery shares and versioned backups.',flush=True)
    subprocess.run([str(python),str(script),'--warm-start'],cwd=destination,env=env,check=True)
    return destination

def main():
    p=argparse.ArgumentParser();p.add_argument('--destination',default=str(Path.home()/'Documents/FlightlineDev'));a=p.parse_args()
    if socket.gethostname().lower()=='bose-lenovo-tst':raise ValueError('run Clone-On-GamePC on gamePC, not the storage host')
    result=clone(a.destination);print('Open this folder in Codex: '+str(result),flush=True)

if __name__=='__main__':main()
