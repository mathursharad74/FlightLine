"""Matched building palette views and moving scenery check; offline packaged runtime."""
from pathlib import Path
import argparse,os,sys,time,json,shutil,subprocess,hashlib
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'Tools/Scenery'));from joystick_fixture import neutral_input
p=argparse.ArgumentParser();p.add_argument('--label',required=True);p.add_argument('--updated',action='store_true');a=p.parse_args();assert a.label in ('Baseline','Updated')
B=R/'Saved/StagedBuilds/Windows';C=R/'WindowsBuild-VR-Candidate';O=R/'Saved/Validation/BuildingColor-20261218'/a.label;O.mkdir(parents=True,exist_ok=True)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):
 b=p.read_bytes();return json.loads(b.decode('utf-16' if b[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'))
exe=B/'Flightline/Binaries/Win64/Flightline.exe'
if a.updated:shutil.copy2(R/'Binaries/Win64/Flightline.exe',exe)
else:shutil.copy2(C/'Flightline/Binaries/Win64/Flightline.exe',exe)
protected={x:(C/'Flightline/Saved'/x).read_bytes() for x in ['Controls/Logitech046D-C215-center.txt','Flightline/session-v1.json','Config/Windows/GameUserSettings.ini']}
env=os.environ.copy()
for k in ('PYTHONHOME','PYTHONPATH'):env.pop(k,None)
results={}
def launch(name,flags,artifact,image=None,flight=False):
 o=O/name;o.mkdir(exist_ok=True)
 for rel,data in protected.items():(B/'Flightline/Saved'/rel).write_bytes(data)
 start=time.time();print('START',a.label,name,flush=True)
 from contextlib import nullcontext
 try:
  with neutral_input(B,o) if flight else nullcontext():
   with (o/'process.log').open('w') as log:subprocess.run([str(exe),'-notraceserver','-nohmd','-FlightlineDesktop','-FlightlineFreeFlight','-unattended','-Windowed','-ResX=1280','-ResY=720','-ForceRes',f'-abslog={o}/game.log',*flags],cwd=os.environ['TEMP'],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=230,check=True)
  src=B/'Flightline/Saved/Validation';assert (src/(artifact+'.json')).stat().st_mtime>=start;j=read(src/(artifact+'.json'));(o/'report.json').write_text(json.dumps(j,indent=2),encoding='utf-8')
  if image:assert (src/image).stat().st_mtime>=start;shutil.copy2(src/image,o/'view.png')
  text=(o/'game.log').read_text(encoding='utf-8',errors='replace');assert not any(v in text for v in ('Fatal error:','Ensure condition failed:','Failed to compile Material','CITY_TILE_REJECTED'))
  results[name]=j;print('DONE',name,flush=True)
 finally:
  for rel,data in protected.items():(B/'Flightline/Saved'/rel).write_bytes(data)
launch('Boston',['-RenderOffscreen','-FlightlineCityReview','-FlightlineStartCity=4930956'],'city-review','city-review.png')
launch('Lexington',['-RenderOffscreen','-FlightlineTownReview','-FlightlineStartCity=4941935'],'city-review','city-review.png')
launch('Flight',['-FlightlineStartCity=4930956','-FlightlineCityBenchmark','-FlightlineLiveFlightBenchmark','-FlightlineLiveFlightSeconds=120','-FlightlinePacedBenchmark','-FlightlineAutomationPilot'],'unreal-live-flight-performance',flight=True)
for n in ['Boston','Lexington']:assert results[n]['rendered_building_parts']>50 and results[n]['rejected_tiles']==0
assert results['Flight']['solver_ready'] and results['Flight']['distance_m']>15000
(O/'results.json').write_text(json.dumps(dict(build_sha256=sha(exe),cooked_assets_sha256={p.name:sha(p) for p in (B/'Flightline/Content/Paks').iterdir() if p.is_file()},protected_sha256={rel:hashlib.sha256(data).hexdigest() for rel,data in protected.items()},results=results),indent=2),encoding='utf-8');print('PASSED',a.label,flush=True)
