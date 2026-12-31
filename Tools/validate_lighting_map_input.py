"""Matched packaged lighting views, input injection and moving-map performance."""
from pathlib import Path
import argparse,json,hashlib,subprocess,shutil,os,sys,time
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'Tools/Scenery'))
from joystick_fixture import neutral_input
def read(p):
 b=p.read_bytes();return json.loads(b.decode('utf-16' if b[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'))
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,j):p.write_text(json.dumps(j,indent=2)+'\n',encoding='utf-8')
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--label',default='Final');args=parser.parse_args();assert Path(args.label).name==args.label and args.label not in ('.','..');out=R/'Saved/Validation/LightingMapInput-20261217'/args.label;out.mkdir(parents=True,exist_ok=True)
 base=R/'WindowsBuild-VR-Candidate';b=R/'Saved/StagedBuilds/Windows';exe=b/'Flightline/Binaries/Win64/Flightline.exe'
 assets={}
 for p in (base/'Flightline/Content/Paks').iterdir():
  if p.is_file():assert sha(p)==sha(b/'Flightline/Content/Paks'/p.name);assets[p.name]=sha(p)
 index=base/'Flightline/SceneryRuntime/TerrainColor/index.json';assert sha(index)==sha(b/'Flightline/SceneryRuntime/TerrainColor/index.json')
 p=exe.with_suffix('.lmi-stage');shutil.copy2(R/'Binaries/Win64/Flightline.exe',p);p.replace(exe)
 for rel in ['Controls/Logitech046D-C215-center.txt','Flightline/session-v1.json','Config/Windows/GameUserSettings.ini']:shutil.copy2(base/'Flightline/Saved'/rel,b/'Flightline/Saved'/rel)
 env=os.environ.copy()
 for k in ('PYTHONPATH','PYTHONHOME'):env.pop(k,None)
 native=out/'Native';native.mkdir(exist_ok=True);start=time.time()
 with (native/'process.log').open('w') as log:subprocess.run(['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(R/'Flightline.uproject'),'-unattended','-nop4','-notraceserver','-DPCVars=HomeScreen.EnableHomeScreen=0','-nohmd','-NullRHI','-nosound','-ExecCmds=Automation RunTests Flightline','-TestExit=Automation Test Queue Empty',f'-ReportExportPath={native}',f'-abslog={native}/native.log'],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=500,check=True)
 assert (native/'index.json').stat().st_mtime>=start;n=read(native/'index.json');assert n['failed']==0 and n['succeeded']>=40
 print('LMI_NATIVE',n['succeeded'],flush=True)
 def launch(name,args,artifact,image=None,fixture=False):
  folder=out/name;folder.mkdir(exist_ok=True);start=time.time();print('LMI_START',name,flush=True)
  from contextlib import nullcontext
  with neutral_input(b,folder) if fixture else nullcontext():
   with (folder/'process.log').open('w') as log:subprocess.run([str(exe),'-notraceserver','-nohmd','-FlightlineDesktop','-FlightlineFreeFlight','-RenderOffscreen','-unattended','-Windowed','-ResX=1600','-ResY=900','-ForceRes',f'-abslog={folder}/game.log',*args],cwd=os.environ['TEMP'],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=240,check=True)
  saved=b/'Flightline/Saved/Validation';p=saved/(artifact+'.json');assert p.stat().st_mtime>=start;j=read(p);write(folder/'report.json',j)
  if image:p=saved/image;assert p.stat().st_mtime>=start;shutil.copy2(p,folder/'view.png')
  text=(folder/'game.log').read_text(encoding='utf-8',errors='replace');assert not any(x in text for x in ('Fatal error:','Ensure condition failed:','Failed to compile Material'))
  if '-FlightlineLegacyLighting' not in args:assert 'SCENE_LIGHTING daytime_EV=13.00' in text and 'cache_EV=8.0' in text
  print('LMI_COMPLETE',name,flush=True);return j
 j=launch('InputMap',['-FlightlineJoystickValidation','-FlightlineInputOwnershipQA'],'unreal-joystick','joystick-status.png',True)
 assert j['solver_ready'] and j['paused'] and j['connected_samples']>100
 assert j['keyboard_interference_samples']>100 and j['maximum_axis_ownership_error']<.0001
 assert j['map_cached_tiles']>=4 and j['map_drawn_frames']>100
 views=['InputMap']
 for name,args in [('Boston-before',['-FlightlineLegacyLighting']),('Boston-after',[]),('Toronto-after',[])]:
  city='Toronto' if 'Toronto' in name else 'Boston';j=launch(name,[f'-FlightlineStartCity={city}','-FlightlineCityReview',*args],'city-review','city-review.png');assert j['pending_tiles']==0;views.append(name)
 j=launch('Runway-night',['-FlightlineStartCity=KBOS','-FlightlineAirportReview=KBOS','-FlightlineAirportReviewMiles=2','-FlightlineAirportReviewNight'],'airport-review','airport-review.png');assert j['lamp_instances']>0;views.append('Runway-night')
 flights={}
 for name,extra in [('Flight-before',['-FlightlineLegacyLighting','-FlightlineNoMiniMap']),('Flight-after',[])]:
  j=launch(name,['-FlightlineStartCity=Boston','-FlightlineCityBenchmark','-FlightlineLiveFlightBenchmark','-FlightlineLiveFlightSeconds=60',*extra],'unreal-live-flight-performance',fixture=True)
  assert j['solver_ready'] and j['distance_m']>8000 and 4000<=j['altitude_ft']<=6000 and not j['hitches_over_50ms'];flights[name]=j['wall_frame']
 ratios={k:flights['Flight-after'][k]/flights['Flight-before'][k] for k in ('median_ms','p95_ms','p99_ms')};assert ratios['median_ms']<=1.05 and ratios['p95_ms']<=1.05 and ratios['p99_ms']<=1.10,ratios
 write(out/'automated-results.json',dict(passed=True,build_sha256=sha(exe),base_build_sha256=sha(base/'Flightline/Binaries/Win64/Flightline.exe'),cooked_assets_sha256=assets,terrain_color_index_sha256=sha(index),native_succeeded=n['succeeded'],views=views,flights=flights,frame_ratios=ratios,visual_review_pending=True,headset_tested=False))
 print('LMI_AUTOMATED_PASS',json.dumps(ratios),flush=True)
if __name__=='__main__':main()
