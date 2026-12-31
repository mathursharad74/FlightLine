"""Compile/test/cook the coastal candidate; accepted package remains untouched."""
from pathlib import Path
import os,subprocess,json,time,sys,shutil
R=Path(__file__).resolve().parents[1];O=R/'Saved/Validation/DaylightBrightness-20261218';E=Path('C:/Program Files/Epic Games/UE_5.8/Engine');env=os.environ.copy()
for k in ('PYTHONHOME','PYTHONPATH'):env.pop(k,None)
def run(name,args):
 print('START',name,flush=True)
 with (O/(name+'.log')).open('w',encoding='utf-8') as log:subprocess.run(args,cwd=R,env=env,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=1000)
 print('DONE',name,flush=True)
for target in ['FlightlineEditor','Flightline']:run(target+'-final',[str(E/'Build/BatchFiles/Build.bat'),target,'Win64','Development','-Project='+str(R/'Flightline.uproject'),'-WaitMutex','-NoUBA','-gather'])
if '--refresh-art' in sys.argv:
 run('prepare-art',[sys.executable,str(R/'Tools/prepare_coastal_art.py')])
 run('materials-refined',[str(E/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(R/'Flightline.uproject'),'-unattended','-nop4','-notraceserver','-DPCVars=HomeScreen.EnableHomeScreen=0','-ini:EditorSettings:[/Script/UnrealEd.AnalyticsPrivacySettings]:bSendUsageData=False','-NullRHI','-ExecutePythonScript='+str(R/'Tools/create_coastal_materials.py'),f'-abslog={O}/materials-refined-engine.log'])
 assert 'COASTAL_MATERIALS_SAVED' in (O/'materials-refined-engine.log').read_text(encoding='utf-8',errors='replace')
N=O/'Native'
if N.exists():N.rename(O/('Native-Previous-'+time.strftime('%H%M%S')))
N.mkdir()
run('native-final',[str(E/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(R/'Flightline.uproject'),'-unattended','-nop4','-notraceserver','-DPCVars=HomeScreen.EnableHomeScreen=0','-ini:EditorSettings:[/Script/UnrealEd.AnalyticsPrivacySettings]:bSendUsageData=False','-nohmd','-NullRHI','-nosound','-ExecCmds=Automation RunTests Flightline','-TestExit=Automation Test Queue Empty',f'-ReportExportPath={N}',f'-abslog={N}/native.log'])
j=json.loads((N/'index.json').read_text(encoding='utf-8-sig'));assert j['failed']==0 and len(j['tests'])==43 and all(t['state']=='Success' for t in j['tests'])
text=(N/'native.log').read_text(encoding='utf-8',errors='replace');assert 'POST https://datarouter' not in text
if '--code-only' in sys.argv:
 shutil.copy2(R/'Binaries/Win64/Flightline.exe',R/'Saved/StagedBuilds/Windows/Flightline/Binaries/Win64/Flightline.exe');print('COASTAL_CODE_READY',flush=True);sys.exit(0)
old=O/('OldStageContainers-'+time.strftime('%H%M%S'));old.mkdir()
for p in (R/'Saved/StagedBuilds/Windows/Flightline/Content/Paks').iterdir():
 if p.is_file() and p.suffix in ('.pak','.ucas','.utoc'):p.rename(old/p.name)
run('cook-stage',[str(E/'Build/BatchFiles/RunUAT.bat'),'BuildCookRun','-project='+str(R/'Flightline.uproject'),'-noP4','-platform=Win64','-clientconfig=Development','-skipbuild','-cook','-stage','-pak','-nocleanstage','-IgnorePaksFromDifferentCookSource','-utf8output'])
print('COASTAL_CANDIDATE_READY',flush=True)
