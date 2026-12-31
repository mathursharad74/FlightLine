"""Visible120second desktop pacing comparison; preserved USB calibration and data."""
from pathlib import Path
import argparse,json,hashlib,subprocess,shutil,os,sys,time,re
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'Tools/Scenery'))
from joystick_fixture import neutral_input
def read(p):
 b=p.read_bytes();return json.loads(b.decode('utf-16' if b[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'))
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,j):p.write_text(json.dumps(j,indent=2)+'\n',encoding='utf-8')
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--label',default='Selected');args=parser.parse_args();assert Path(args.label).name==args.label and args.label not in ('.','..');out=R/'Saved/Validation/FramePacing-20261217'/args.label;out.mkdir(parents=True,exist_ok=True)
 base=R/'WindowsBuild-VR-Candidate';b=R/'Saved/StagedBuilds/Windows';exe=b/'Flightline/Binaries/Win64/Flightline.exe';assets={}
 for p in (base/'Flightline/Content/Paks').iterdir():
  if p.is_file():assert sha(p)==sha(b/'Flightline/Content/Paks'/p.name);assets[p.name]=sha(p)
 assert sha(base/'Flightline/SceneryRuntime/TerrainColor/index.json')==sha(b/'Flightline/SceneryRuntime/TerrainColor/index.json')
 policy=read(R/'Saved/Validation/Offline/firewall-policy.json');assert any(x['installed'] and x['direction']=='Outbound' and Path(x['program'])==exe for x in policy['rules'])
 p=exe.with_suffix('.pacing-stage');shutil.copy2(R/'Binaries/Win64/Flightline.exe',p);p.replace(exe)
 protected={x:(base/'Flightline/Saved'/x).read_bytes() for x in ['Controls/Logitech046D-C215-center.txt','Flightline/session-v1.json','Config/Windows/GameUserSettings.ini']}
 env=os.environ.copy()
 for k in ('PYTHONPATH','PYTHONHOME'):env.pop(k,None)
 native=out/'Native';native.mkdir(exist_ok=True);start=time.time()
 with (native/'process.log').open('w') as log:subprocess.run(['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(R/'Flightline.uproject'),'-unattended','-nop4','-notraceserver','-DPCVars=HomeScreen.EnableHomeScreen=0','-nohmd','-NullRHI','-nosound','-ExecCmds=Automation RunTests Flightline','-TestExit=Automation Test Queue Empty',f'-ReportExportPath={native}',f'-abslog={native}/native.log'],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=500,check=True)
 assert (native/'index.json').stat().st_mtime>=start;n=read(native/'index.json');assert n['failed']==0 and n['succeeded']>=40
 print('PACING_NATIVE',n['succeeded'],flush=True)
 settings=protected['Config/Windows/GameUserSettings.ini'].decode('utf-8-sig');width=int(re.search(r'^ResolutionSizeX=(\d+)',settings,re.M)[1]);height=int(re.search(r'^ResolutionSizeY=(\d+)',settings,re.M)[1])
 def launch(name,args,artifact,image=None,flight=False):
  folder=out/name;folder.mkdir(exist_ok=True)
  for x,data in protected.items():p=b/'Flightline/Saved'/x;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
  start=time.time();print('PACING_START',name,flush=True)
  from contextlib import nullcontext
  try:
   with neutral_input(b,folder) if flight else nullcontext():
    with (folder/'process.log').open('w') as log:subprocess.run([str(exe),'-notraceserver','-nohmd','-FlightlineDesktop','-FlightlineFreeFlight','-unattended','-Windowed',f'-ResX={width}',f'-ResY={height}','-ForceRes',f'-abslog={folder}/game.log',*args],env=env,cwd=os.environ['TEMP'],stdout=log,stderr=subprocess.STDOUT,timeout=260,check=True)
   saved=b/'Flightline/Saved/Validation';p=saved/(artifact+'.json');assert p.stat().st_mtime>=start;j=read(p);write(folder/'report.json',j)
   if image:p=saved/image;assert p.stat().st_mtime>=start;shutil.copy2(p,folder/'view.png')
   text=(folder/'game.log').read_text(encoding='utf-8',errors='replace');assert not any(x in text for x in ('Fatal error:','Ensure condition failed:','Failed to compile Material'))
   tiles={}
   for stride,t in re.findall(r'REGIONAL_STREAM .*?stride=(\d+) prepare_ms=([\d.]+)',text):tiles.setdefault(stride,[]).append(float(t))
   prep={k:dict(samples=len(v),median_ms=sorted(v)[len(v)//2],max_ms=max(v)) for k,v in tiles.items()};write(folder/'terrain-preparation.json',prep)
   print('PACING_COMPLETE',name,flush=True);return j,prep
  finally:
   for x,data in protected.items():(b/'Flightline/Saved'/x).write_bytes(data)
 flights={};preparations={}
 for name,flags in [('Baseline',['-FlightlineUnpacedDesktop','-FlightlineLegacyDensityBudget','-FlightlineLegacyTerrainFilter']),('Optimized',['-FlightlinePacedBenchmark'])]:
  j,p=launch(name,['-FlightlineStartCity=Boston','-FlightlineCityBenchmark','-FlightlineLiveFlightBenchmark','-FlightlineLiveFlightSeconds=120',*flags],'unreal-live-flight-performance',flight=True)
  assert j['solver_ready'] and j['distance_m']>15000 and 4000<=j['altitude_ft']<=6000
  flights[name]=j;preparations[name]=p
 j,_=launch('MapControls',['-RenderOffscreen','-FlightlineJoystickValidation','-FlightlineInputOwnershipQA'],'unreal-joystick','joystick-status.png',True)
 assert j['connected_samples']>100 and j['maximum_axis_ownership_error']<.0001 and j['map_drawn_frames']>100
 optimized=flights['Optimized'];w=optimized['wall_frame'];present=optimized.get('presentation',{});intervals=present.get('consecutive_intervals',0);held=present.get('held_refreshes',0);presentation_good=intervals>=max(1000,w['samples']*.5) and held/max(1,intervals+held)<=.005;app_cadence_good=w['p95_ms']<=20 and w['p99_ms']<=25;passed=optimized['r.VSync']==1 and optimized['t.MaxFPS']==0 and not optimized['hitches_over_50ms'] and 15.5<=w['median_ms']<=18.5 and (app_cadence_good or presentation_good) and w['over_33.33ms']/w['samples']<=.005
 write(out/'automated-results.json',dict(passed=passed,build_sha256=sha(exe),previous_build_sha256=sha(base/'Flightline/Binaries/Win64/Flightline.exe'),resolution=[width,height],native_succeeded=n['succeeded'],app_cadence_good=app_cadence_good,presentation_good=presentation_good,flights={k:{x:j[x] for x in ['startup_wall_frame','wall_frame','gpu','game_thread_work','render_thread_work','rhi_thread_work','scenery_game_thread_work','presentation','r.VSync','t.MaxFPS']} for k,j in flights.items()},terrain_preparation=preparations,cooked_assets_sha256=assets,visual_review_pending=True,physical_headset_tested=False,scope='Visible desktop application cadence plus nonblocking DXGI flip statistics when available; multi-monitor limitations and skipped samples remain; not independent photodiode/headset measurement'))
 print('PACING_RESULT',json.dumps(dict(passed=passed,wall=w)),flush=True);assert passed,'Pacing acceptance failed; inspect actual data before promotion'
if __name__=='__main__':main()
