"""Build, regression-test and cook the water candidate without changing release."""
from pathlib import Path
import subprocess,os,json,time,hashlib,argparse
parser=argparse.ArgumentParser();parser.add_argument("--materials-only",action="store_true");options=parser.parse_args()
R=Path(__file__).resolve().parents[1];O=R/'Saved/Validation/Water-20261218'
engine=Path('C:/Program Files/Epic Games/UE_5.8/Engine')
env=os.environ.copy()
for k in ('PYTHONPATH','PYTHONHOME'):env.pop(k,None)
def run(name,args,timeout):
    print('START',name,flush=True)
    with (O/(name+'.log')).open('w',encoding='utf-8') as log:subprocess.run(args,cwd=R,env=env,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=timeout)
    print('COMPLETE',name,flush=True)
build=str(engine/'Build/BatchFiles/Build.bat');project=str(R/'Flightline.uproject')
if not options.materials_only:
 run('editor-build-final',[build,'FlightlineEditor','Win64','Development','-Project='+project,'-WaitMutex','-NoUBA','-gather'],600)
 run('game-build',[build,'Flightline','Win64','Development','-Project='+project,'-WaitMutex','-NoUBA','-gather'],600)
 native=O/'Native';native.mkdir(exist_ok=True);start=time.time()
 run('native-process',[str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-unattended','-nop4','-notraceserver','-DPCVars=HomeScreen.EnableHomeScreen=0','-nohmd','-NullRHI','-nosound','-ExecCmds=Automation RunTests Flightline','-TestExit=Automation Test Queue Empty',f'-ReportExportPath={native}',f'-abslog={native}/native.log'],500)
 p=native/'index.json';assert p.stat().st_mtime>=start
 j=json.loads(p.read_text(encoding='utf-8-sig'));assert j['failed']==0 and j['succeeded']>=41,j
else:
 built=(R/'Binaries/Win64/Flightline.exe').stat().st_mtime
 assert all(p.stat().st_mtime<=built for p in (R/'Source').rglob('*') if p.suffix in ('.cpp','.h','.cs')),'Native sources changed: run full builder'
 start=time.time()
 j=json.loads((O/'Native/index.json').read_text(encoding='utf-8-sig'));assert j['failed']==0 and j['succeeded']>=41
 run('material-only-process',[str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-ExecutePythonScript='+str(R/'Tools/create_water_materials.py'),'-unattended','-nop4','-nosplash','-NullRHI','-notraceserver','-DPCVars=HomeScreen.EnableHomeScreen=0',f'-abslog={O}/material-only-import.log'],300)
 assert (O/'material-only-import.log').stat().st_mtime>=start and (O/'material-import.json').stat().st_mtime>=start
 assert 'FILTERED_WATER_MATERIALS_SAVED' in (O/'material-only-import.log').read_text(encoding='utf-8',errors='replace')
# NoCleanStage can silently reuse old containers; UnrealPak also refuses overwrite.
old=O/('OldContainers-'+time.strftime('%Y%m%d-%H%M%S'));old.mkdir()
for p in (R/'Saved/StagedBuilds/Windows/Flightline/Content/Paks').iterdir():
    if p.is_file() and p.suffix in ('.pak','.ucas','.utoc'):p.rename(old/p.name)
run('cook-stage',[str(engine/'Build/BatchFiles/RunUAT.bat'),'BuildCookRun','-project='+project,'-noP4','-platform=Win64','-clientconfig=Development','-skipbuild','-cook','-stage','-pak','-nocleanstage','-IgnorePaksFromDifferentCookSource','-utf8output'],2400)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert sha(R/'Saved/StagedBuilds/Windows/Flightline/Content/Paks/Flightline-Windows.ucas')!=sha(R/'WindowsBuild-VR-Candidate/Flightline/Content/Paks/Flightline-Windows.ucas'),'Cooked container was reused'
(O/'candidate-built.json').write_text(json.dumps(dict(native_passed=j['succeeded'],native_tests_repeated=not options.materials_only,cooked=True,published=False),indent=2),encoding='utf-8')
