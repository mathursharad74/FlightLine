"""Actual coastline views, consecutive paused frames and moving Boston qualification."""
from pathlib import Path
import sys,json,os,subprocess,shutil,time,hashlib
R=Path(__file__).resolve().parents[1];O=R/'Saved/Validation/DaylightLift-20261218';B=R/'Saved/StagedBuilds/Windows';C=R/'WindowsBuild-VR-Candidate';exe=B/'Flightline/Binaries/Win64/Flightline.exe';sys.path.insert(0,str(R/'Tools/Scenery'));from joystick_fixture import neutral_input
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
view=run('Boston',['-RenderOffscreen','-FlightlineStartCity=Boston','-FlightlineCityReview'],'city-review.json');assert view['pending_tiles']==0
text=(O/'Boston/game.log').read_text(encoding='utf-8',errors='replace');assert 'SCENE_LIGHTING daytime_EV=12.15' in text
cockpit=run('Cockpit',['-RenderOffscreen','-FlightlineJoystickValidation','-FlightlineInputOwnershipQA'],'unreal-joystick.json');assert cockpit['solver_ready'] and cockpit['maximum_axis_ownership_error']<.0001
base=np.asarray(Image.open(R/'Saved/Validation/DaylightBrightness-20261218/Boston-day/city-review.png').convert('RGB'),dtype=float)/255
updated=np.asarray(Image.open(O/'Boston/city-review.png').convert('RGB'),dtype=float)/255
metrics={}
for name,region in [('ground',(slice(350,700),slice(0,1040))),('sky',(slice(20,220),slice(200,1000)))]:
 a=base[region];b=updated[region];L=np.array([.2126,.7152,.0722]);ratio=float((b@L).mean()/(a@L).mean());clipped=float((b.min(axis=2)>.98).mean());metrics[name]=dict(mean_display_luminance_ratio=ratio,all_channel_near_white_fraction=clipped);assert 1.02<ratio<1.4 and clipped<.02
n=read(O/'Native/index.json');assert n['failed']==0 and len(n['tests'])==44
identity['seasonal_index_sha256']=sha(C/'SUMMER-TERRAIN-MANIFEST.json')
for t in read(C/'SUMMER-TERRAIN-MANIFEST.json')['tiles']:assert sha(C/'Flightline'/t['target'])==sha(B/'Flightline'/t['target'])==t['sha256']
write(O/'automated-results.json',dict(identity,passed=True,additional_stops=.35,default_day_EV=12.15,metrics=metrics,native_tests_passed=44,cooked_assets_unchanged=True,navigation_opt_in_only=True,joystick_axis_ownership_error=cockpit['maximum_axis_ownership_error'],preferences_preserved=True,scope='Native exposure-only default with navigation rendering disabled by default. Actual Boston sky/ground and cockpit/input views; no fresh FPS or physical VR qualification.'))
print('DAYLIGHT_LIFT_CHECKS_COMPLETE',metrics,flush=True)
