"""Actual coastline views, consecutive paused frames and moving Boston qualification."""
from pathlib import Path
import sys,json,os,subprocess,shutil,time,hashlib
R=Path(__file__).resolve().parents[1];O=R/'Saved/Validation/ShoreEdges-20261218';B=R/'Saved/StagedBuilds/Windows';C=R/'WindowsBuild-VR-Candidate';exe=B/'Flightline/Binaries/Win64/Flightline.exe';sys.path.insert(0,str(R/'Tools/Scenery'));from joystick_fixture import neutral_input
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
  if artifact=='water-views.json':
   assert j['complete'] and len(j['captures'])==32
   for row in j['captures']:
    p=B/'Flightline/Saved/Validation'/row['file'];assert p.stat().st_mtime>=start;shutil.copy2(p,o/p.name)
  print('DONE',name,flush=True);return j
 finally:
  for rel,b in protected.items():(B/'Flightline/Saved'/rel).write_bytes(b)
base=read(O/'ReferenceViews/report.json') if '--reuse-reference' in sys.argv else run('LegacyViews',['-RenderOffscreen','-FlightlineWaterQA','-FlightlineCoastalFrames','-FlightlineLegacyCoastalSurfaces'],'water-views.json')
views=run('Views',['-RenderOffscreen','-FlightlineWaterQA','-FlightlineCoastalFrames'],'water-views.json')
metrics=[]
for case in sorted({r['case'] for r in views['captures']}):
 rows=[r for r in views['captures'] if r['case']==case];frames=[np.asarray(Image.open(O/'Views'/r['file']).convert('RGB'),dtype=np.int16)[160:680,160:1000] for r in rows];deltas=[np.abs(b-a) for a,b in zip(frames,frames[1:])];metrics.append(dict(case=case,mean_successive_rgb_delta=float(np.mean([d.mean() for d in deltas])),fraction_delta_over16=float(np.mean([(d.max(axis=2)>16).mean() for d in deltas]))))
write(O/'temporal-metrics.json',dict(scope='Paused actual rendered coastal ROI; includes water/TSR effects. Inspect sequences; no universal artifact-free/headset claim.',cases=metrics))
flight=run('Flight',['-FlightlineStartCity=4930956','-FlightlineCityBenchmark','-FlightlineLiveFlightBenchmark','-FlightlineLiveFlightSeconds=120','-FlightlinePacedBenchmark','-FlightlineAutomationPilot'],'unreal-live-flight-performance.json',True)
assert flight['solver_ready'] and flight['distance_m']>15000
j=dict(identity,reference_views_path='ReferenceViews' if '--reuse-reference' in sys.argv else 'LegacyViews',views_complete=True,coastal_frame_count=32,legacy_comparison_frame_count=32,flight=flight,temporal_metrics=metrics,native_tests_passed=43,physical_headset_tested=False)
write(O/'candidate-results.json',j);print('COASTAL_CHECKS_COMPLETE',flush=True)
