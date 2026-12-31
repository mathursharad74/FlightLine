"""Actual coastline views, consecutive paused frames and moving Boston qualification."""
from pathlib import Path
import sys,json,os,subprocess,shutil,time,hashlib
R=Path(__file__).resolve().parents[1];O=R/'Saved/Validation/MountWashingtonHUD-20261218';B=R/'Saved/StagedBuilds/Windows';C=R/'WindowsBuild-VR-Candidate';exe=B/'Flightline/Binaries/Win64/Flightline.exe';sys.path.insert(0,str(R/'Tools/Scenery'));from joystick_fixture import neutral_input
sys.path.insert(0,str(R/'Tools/CityPython'));import numpy as np;from PIL import Image
protected={rel:(C/'Flightline/Saved'/rel).read_bytes() for rel in ['Controls/Logitech046D-C215-center.txt','Flightline/session-v1.json','Config/Windows/GameUserSettings.ini']}
def read(p):
 b=p.read_bytes();return json.loads(b.decode('utf-16' if b[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'))
def write(p,j):p.write_text(json.dumps(j,indent=2)+'\n',encoding='utf-8')
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
identity=dict(build_sha256=sha(exe),cooked_assets_sha256={p.name:sha(p) for p in (B/'Flightline/Content/Paks').iterdir() if p.is_file()},coastal_index_sha256=sha(B/'Flightline/SceneryRuntime/CoastalSurfaces/index.json'),protected_sha256={rel:hashlib.sha256(b).hexdigest() for rel,b in protected.items()})
assert sha(exe)==sha(R/'Binaries/Win64/Flightline.exe');assert all(sha(C/'Flightline/Content/Paks'/n)==h for n,h in identity['cooked_assets_sha256'].items())
identity['shore_index_sha256']=sha(B/'Flightline/SceneryRuntime/Northeast/shoreline-index.json')
env=os.environ.copy()
for k in ('PYTHONHOME','PYTHONPATH'):env.pop(k,None)
def run(name,args,artifact,flight=False):
 o=O/name;o.mkdir(exist_ok=True)
 for rel,b in protected.items():(B/'Flightline/Saved'/rel).write_bytes(b)
 start=time.time();print('START',name,flush=True)
 from contextlib import nullcontext
 try:
  with neutral_input(B,o) if flight else nullcontext():
   with (o/'process.log').open('w') as log:subprocess.run([str(exe),'-notraceserver','-nohmd','-FlightlineDesktop','-FlightlineFreeFlight','-FlightlineMountWashingtonNavigation','-unattended','-Windowed','-ResX=1280','-ResY=720','-ForceRes',f'-abslog={o}/game.log',*args],cwd=os.environ['TEMP'],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=300,check=True)
  p=B/'Flightline/Saved/Validation'/artifact;assert p.stat().st_mtime>=start;j=read(p);write(o/'report.json',j)
  text=(o/'game.log').read_text(encoding='utf-8',errors='replace');assert not any(x in text for x in ['Fatal error:','Ensure condition failed:','Failed to compile Material','POST https://','GET https://'])
  if artifact=='unreal-capture-stability.json':
   for name in ['cockpit-forward.png','cockpit-down.png','cockpit-right.png','paused-repeat-0.png','paused-repeat-1.png','paused-repeat-2.png']:
    p=B/'Flightline/Saved/Validation'/name;assert p.stat().st_mtime>=start;shutil.copy2(p,o/p.name)
  if artifact=='city-review.json':
   p=B/'Flightline/Saved/Validation/city-review.png';assert p.stat().st_mtime>=start;shutil.copy2(p,o/p.name)
  if artifact=='unreal-joystick.json':
   p=B/'Flightline/Saved/Validation/joystick-status.png';assert p.stat().st_mtime>=start;shutil.copy2(p,o/p.name)
  if artifact=='airport-review.json':
   p=B/'Flightline/Saved/Validation/airport-review.png';assert p.stat().st_mtime>=start;shutil.copy2(p,o/p.name)
  if artifact=='water-views.json':
   assert j['complete'] and len(j['captures'])==32
   for row in j['captures']:
    p=B/'Flightline/Saved/Validation'/row['file'];assert p.stat().st_mtime>=start;shutil.copy2(p,o/p.name)
  print('DONE',name,flush=True);return j
 finally:
  for rel,b in protected.items():(B/'Flightline/Saved'/rel).write_bytes(b)
identity['seasonal_index_sha256']=sha(C/'SUMMER-TERRAIN-MANIFEST.json')
for t in read(C/'SUMMER-TERRAIN-MANIFEST.json')['tiles']:assert sha(C/'Flightline'/t['target'])==sha(B/'Flightline'/t['target'])==t['sha256']
previous=read(O/'automated-results.json');assert previous['build_sha256']==identity['build_sha256']
archive=O/'RejectedFlight-99ms';archive.mkdir(exist_ok=False)
for name in ['Flight','automated-results.json']:shutil.move(str(O/name),str(archive/name))
flight=run('Flight',['-FlightlineStartCity=4930956','-FlightlineCityBenchmark','-FlightlineLiveFlightBenchmark','-FlightlineLiveFlightSeconds=120','-FlightlinePacedBenchmark','-FlightlineAutomationPilot'],'unreal-live-flight-performance.json',True)
assert flight['solver_ready'] and flight['distance_m']>15000
n=read(O/'Native/index.json');assert n['failed']==0 and len(n['tests'])==44
baseline=read(R/'Saved/Validation/DaylightBrightness-20261218/Flight/report.json');w=flight['wall_frame'];p=flight['presentation'];ratios=dict(median=w['median_ms']/baseline['wall_frame']['median_ms'],gpu_p95=flight['gpu']['p95_ms']/baseline['gpu']['p95_ms'])
passed=not flight['hitches_over_50ms'] and w['over_33.33ms']/w['samples']<=.005 and ratios['median']<1.03 and ratios['gpu_p95']<1.15 and ((w['p95_ms']<22 and w['p99_ms']<25) or (p['consecutive_intervals']>3000 and p['held_refreshes']/p['consecutive_intervals']<=.005))
write(O/'automated-results.json',dict(identity,passed=passed,flight=flight,ratios=ratios,native_tests_passed=44,physical_headset_tested=False));assert passed
print('MOUNTAIN_NAV_CHECKS_COMPLETE',flush=True)
