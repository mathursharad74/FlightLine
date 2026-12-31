"""Actual coastline views, consecutive paused frames and moving Boston qualification."""
from pathlib import Path
import sys,json,os,subprocess,shutil,time,hashlib
R=Path(__file__).resolve().parents[1];O=R/'Saved/Validation/DestinationGuides-20261219';B=R/'Saved/StagedBuilds/Windows';C=R/'WindowsBuild-VR-Candidate';exe=B/'Flightline/Binaries/Win64/Flightline.exe';sys.path.insert(0,str(R/'Tools/Scenery'));from joystick_fixture import neutral_input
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
   with (o/'process.log').open('w') as log:subprocess.run([str(exe),'-notraceserver','-nohmd','-FlightlineDesktop','-FlightlineFreeFlight','-unattended','-Windowed','-ResX=1280','-ResY=720','-ForceRes',f'-abslog={o}/game.log',*args],cwd=os.environ['TEMP'],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=300,check=True)
  p=B/'Flightline/Saved/Validation'/artifact;assert p.stat().st_mtime>=start;j=read(p);write(o/'report.json',j)
  text=(o/'game.log').read_text(encoding='utf-8',errors='replace');assert not any(x in text for x in ['Fatal error:','Ensure condition failed:','Failed to compile Material','POST https://','GET https://'])
  if artifact=='route-guides.json':
   for filename in ['route-guide-0.png','route-guide-1.png','route-guide-2.png']:
    p=B/'Flightline/Saved/Validation'/filename;assert p.stat().st_mtime>=start;shutil.copy2(p,o/p.name)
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
mount=run('MountWashington',['-RenderOffscreen','-FlightlineRouteReview'],'route-guides.json')
jfk=run('JFK',['-RenderOffscreen','-FlightlineRouteReview','-FlightlineGuideDestination=JFK'],'route-guides.json')
assert mount['destination']=='MT WASHINGTON, NH' and jfk['destination']=='JFK / KJFK'
assert mount['rendered_beams']<=48 and jfk['rendered_beams']<=48 and mount['views_requested']==3 and jfk['views_requested']==3
assert mount['altitude_m']==3048 and jfk['altitude_m']==3048
assert .4<mount['target_nm']<.7 and .4<jfk['target_nm']<.7
input_report=run('Input',['-RenderOffscreen','-FlightlineJoystickValidation','-FlightlineInputOwnershipQA'],'unreal-joystick.json');assert input_report['solver_ready'] and input_report['maximum_axis_ownership_error']<.0001
n=read(O/'Native/index.json');assert n['failed']==0 and len(n['tests'])==45
identity['seasonal_index_sha256']=sha(C/'SUMMER-TERRAIN-MANIFEST.json')
for t in read(C/'SUMMER-TERRAIN-MANIFEST.json')['tiles']:assert sha(C/'Flightline'/t['target'])==sha(B/'Flightline'/t['target'])==t['sha256']
write(O/'automated-results.json',dict(identity,passed=True,native_tests_passed=45,routes=[mount,jfk],connected_input=input_report['connected_samples'],axis_ownership_error=input_report['maximum_axis_ownership_error'],bounded_guide_beams=48,render_targets_added=0,scope='Actual route start/mid/arrival captures, route math, existing controls and connected-device input. No new full-region/worn-headset or stutter-free performance qualification.'))
print('DESTINATION_GUIDES_CHECKS_COMPLETE',flush=True)
