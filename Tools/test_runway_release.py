"""Current-code regression, actual moving captures and matched texture performance."""
from pathlib import Path
import os,subprocess,json,shutil,hashlib,time,sys
R=Path(__file__).resolve().parents[1];O=R/'Saved/Validation/RunwayTexture-20261218'
env=os.environ.copy()
for k in ('PYTHONPATH','PYTHONHOME'):env.pop(k,None)
def run(name,args,timeout=600):
    print('START',name,flush=True)
    with (O/(name+'.log')).open('w',encoding='utf-8') as log:subprocess.run(args,cwd=R,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=timeout,check=True)
    print('COMPLETE',name,flush=True)
native=O/'Native-Pilot';native.mkdir(exist_ok=True);start=time.time()
run('native-pilot-process',['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(R/'Flightline.uproject'),'-unattended','-nop4','-notraceserver','-DPCVars=HomeScreen.EnableHomeScreen=0','-nohmd','-NullRHI','-nosound','-ExecCmds=Automation RunTests Flightline','-TestExit=Automation Test Queue Empty',f'-ReportExportPath={native}',f'-abslog={native}/native.log'])
p=native/'index.json';assert p.stat().st_mtime>=start;j=json.loads(p.read_text(encoding='utf-8-sig'));assert j['failed']==0 and j['succeeded']>=40
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
b=R/'Saved/StagedBuilds/Windows';exe=b/'Flightline/Binaries/Win64/Flightline.exe';temp=exe.with_suffix('.runway-stage');shutil.copy2(R/'Binaries/Win64/Flightline.exe',temp);temp.replace(exe)
identity=dict(build_sha256=sha(exe),cooked_assets_sha256={p.name:sha(p) for p in (b/'Flightline/Content/Paks').iterdir() if p.is_file()})
(O/'candidate-identity.json').write_text(json.dumps(identity,indent=2),encoding='utf-8')
# Keep the first attempt and its hardware-motion failure separate from acceptance.
prior=O/'PreAutomationPilot';prior.mkdir(exist_ok=True)
for name in ('InputMap','Runway-night','Regional-day','views-results.json'):
    p=O/name
    if p.is_dir():shutil.copytree(p,prior/name,dirs_exist_ok=True)
    elif p.exists():shutil.copy2(p,prior/name)
run('moving-captures',[sys.executable,str(R/'Tools/validate_runway_motion.py'),'--cases','surface-baseline','cockpit-baseline','--label','RunwayTexture-Pilot-20261218','--width','1600','--height','900','--candidate-manifest',str(O/'candidate-identity.json'),'--automation-pilot'])
run('performance-views',[sys.executable,str(R/'Tools/validate_runway_candidate.py')],900)
