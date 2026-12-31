"""Offline packaged ground-roll capture and matched runway-layer ablations."""
from pathlib import Path
import argparse,json,hashlib,os,subprocess,shutil,sys,time
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'Tools/Scenery'))
from joystick_fixture import neutral_input
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):
 raw=p.read_bytes();return json.loads(raw.decode('utf-16' if raw[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'))
a=argparse.ArgumentParser();a.add_argument('--cases',nargs='+',default=['cockpit-baseline','surface-baseline','surface-no-legacy','surface-no-procedural']);a.add_argument('--label',default='Diagnosis');a.add_argument('--width',type=int,default=1920);a.add_argument('--height',type=int,default=1080);a.add_argument('--live-display',action='store_true');a.add_argument('--candidate-manifest',type=Path);a.add_argument('--automation-pilot',action='store_true');n=a.parse_args()
base=R/'WindowsBuild-VR-Candidate';b=R/'Saved/StagedBuilds/Windows';out=R/'Saved/Validation/RunwayVisualQA-20261217'/n.label;out.mkdir(parents=True,exist_ok=True)
assert b.resolve().is_relative_to(R/'Saved/StagedBuilds')
assets={}
identity=read(n.candidate_manifest) if n.candidate_manifest else None
for p in (base/'Flightline/Content/Paks').iterdir():
 if p.is_file():
  actual=sha(b/'Flightline/Content/Paks'/p.name);expected=identity['cooked_assets_sha256'][p.name] if identity else sha(p);assert actual==expected,p.name;assets[p.name]=actual
exe=b/'Flightline/Binaries/Win64/Flightline.exe';temporary=exe.with_suffix('.qa-stage');shutil.copy2(R/'Binaries/Win64/Flightline.exe',temporary);temporary.replace(exe)
if identity:assert sha(exe)==identity['build_sha256']
for rel in ['Controls/Logitech046D-C215-center.txt','Flightline/session-v1.json','Config/Windows/GameUserSettings.ini']:
 target=b/'Flightline/Saved'/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(base/'Flightline/Saved'/rel,target)
policy=read(R/'Saved/Validation/Offline/firewall-policy.json');assert any(x['installed'] and x['direction']=='Outbound' and Path(x['program'])==exe for x in policy['rules']),'QA package offline block missing'
env=os.environ.copy();env.pop('PYTHONPATH',None);env.pop('PYTHONHOME',None)
cases=[]
for case in n.cases:
 folder=out/case;folder.mkdir(exist_ok=True);start=time.time();args=[str(exe),'-notraceserver','-nohmd','-FlightlineDesktop','-FlightlineFreeFlight','-FlightlineLiveFlightBenchmark','-FlightlineRunwayVisualQA','-RenderOffscreen','-unattended','-Windowed','-ResX=1920','-ResY=1080','-ForceRes',f'-abslog={folder}/game.log']
 if case.startswith('surface-'):args.append('-FlightlineRunwaySurfaceCamera')
 if 'no-legacy' in case:args.append('-FlightlineRunwayHideLegacy')
 if 'no-procedural' in case:args.append('-FlightlineRunwayHideProcedural')
 if 'no-rt' in case:args.append('-FlightlineRunwayNoRT')
 if 'no-aa' in case:args.append('-ExecCmds=r.AntiAliasingMethod 0')
 if 'no-gi' in case:args.append('-ExecCmds=r.Lumen.DiffuseIndirect.Allow 0,r.AmbientOcclusionLevels 0')
 if 'mip-bias' in case:args.append('-ExecCmds=r.MipMapLODBias 2')
 if 'freeze-hud' in case:args.append('-FlightlineFreezeHUD')
 if 'no-own-shadow' in case:args.append('-FlightlineNoOwnShadow')
 if 'no-own-rt' in case:args.append('-FlightlineNoOwnRT')
 if 'no-hud-glass' in case:args.append('-FlightlineNoHUDGlass')
 args=[f'-ResX={n.width}' if x.startswith('-ResX=') else f'-ResY={n.height}' if x.startswith('-ResY=') else x for x in args]
 if n.live_display:args.remove('-RenderOffscreen');args.append('-FlightlineRunwayLiveDisplay')
 if 'vsync-on' in case:args.append('-ExecCmds=r.VSync 1')
 if 'vsync-off' in case:args.append('-ExecCmds=r.VSync 0')
 if n.automation_pilot:args.append('-FlightlineAutomationPilot')
 print('RUNWAY_QA_START',case,flush=True)
 from contextlib import nullcontext
 with nullcontext() if n.automation_pilot else neutral_input(b,folder):
  with (folder/'process.log').open('w',encoding='utf-8') as log:subprocess.run(args,cwd=os.environ.get('TEMP',str(R)),stdout=log,stderr=subprocess.STDOUT,env=env,timeout=150,check=True)
 src=b/'Flightline/Saved/Validation/runway-motion.json';assert src.stat().st_mtime>=start
 report=read(src)
 for frame in report['captures']:
  p=src.parent/frame['file'];assert p.stat().st_mtime>=start and frame['saved'];shutil.copy2(p,folder/p.name);frame['sha256']=sha(folder/p.name)
 report.update(build_sha256=sha(exe),case=case,cooked_assets_sha256=assets,automation_pilot=n.automation_pilot)
 if n.automation_pilot:assert 'AUTOMATION_PILOT primary_axes=neutral' in (folder/'game.log').read_text(encoding='utf-8',errors='replace')
 (folder/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
 print('RUNWAY_QA_COMPLETE',case,json.dumps({k:report[k] for k in ['passed_capture_integrity','max_ias_knots','distance_m','visible_legacy_runways','procedural_runways']}),flush=True)
 assert report['passed_display_replay'] if n.live_display else report['passed_capture_integrity'],'Replay/capture incomplete; do not infer visual stability'
 cases.append(case)
(out/'captures-complete.json').write_text(json.dumps({'cases':cases,'build_sha256':sha(exe),'visual_review_pending':True},indent=2)+'\n',encoding='utf-8')
