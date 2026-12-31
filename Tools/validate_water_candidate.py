"""Actual packaged water views and visible matched material-performance flights."""
from pathlib import Path
import os,sys,json,hashlib,subprocess,shutil,time,argparse
R=Path(__file__).resolve().parents[1];O=R/'Saved/Validation/Water-20261218'
parser=argparse.ArgumentParser();parser.add_argument('--views-only',action='store_true');parser.add_argument('--reuse-views',action='store_true');args=parser.parse_args()
def read(p):
 b=p.read_bytes();return json.loads(b.decode('utf-16' if b[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'))
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,j):p.write_text(json.dumps(j,indent=2)+'\n',encoding='utf-8')
base=R/'WindowsBuild-VR-Candidate';b=R/'Saved/StagedBuilds/Windows';exe=b/'Flightline/Binaries/Win64/Flightline.exe'
assert read(O/'candidate-built.json')['cooked'];assert sha(exe)==sha(R/'Binaries/Win64/Flightline.exe')
paks=b/'Flightline/Content/Paks';assets={p.name:sha(p) for p in paks.iterdir() if p.is_file()}
assert assets['Flightline-Windows.ucas']!=sha(base/'Flightline/Content/Paks/Flightline-Windows.ucas')
identity=dict(build_sha256=sha(exe),cooked_assets_sha256=assets);write(O/'candidate-identity.json',identity)
protected={x:(base/'Flightline/Saved'/x).read_bytes() for x in ['Controls/Logitech046D-C215-center.txt','Flightline/session-v1.json','Config/Windows/GameUserSettings.ini']}
policy=read(R/'Saved/Validation/Offline/firewall-policy.json');assert any(x['installed'] and x['direction']=='Outbound' and Path(x['program'])==exe for x in policy['rules'])
env=os.environ.copy()
for k in ('PYTHONHOME','PYTHONPATH'):env.pop(k,None)
def launch(name,flags,artifact,images=()):
 folder=O/name;folder.mkdir(exist_ok=True);start=time.time()
 for rel,data in protected.items():p=b/'Flightline/Saved'/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
 print('START',name,flush=True)
 try:
  with (folder/'process.log').open('w',encoding='utf-8') as log:subprocess.run([str(exe),'-notraceserver','-nohmd','-FlightlineDesktop','-FlightlineFreeFlight','-unattended','-Windowed','-ResX=1280','-ResY=720','-ForceRes',f'-abslog={folder}/game.log',*flags],cwd=os.environ['TEMP'],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=300,check=True)
  saved=b/'Flightline/Saved/Validation';p=saved/(artifact+'.json');assert p.stat().st_mtime>=start;j=read(p)
  j['_qa_build_sha256']=sha(exe);j['_qa_assets_sha256']={p.name:sha(p) for p in paks.iterdir() if p.is_file()};write(folder/'report.json',j)
  for image in images:p=saved/image;assert p.stat().st_mtime>=start;shutil.copy2(p,folder/image)
  text=(folder/'game.log').read_text(encoding='utf-8',errors='replace');assert not any(x in text for x in ('Fatal error:','Failed to compile Material','Ensure condition failed:','invalid parameter Water'))
  print('COMPLETE',name,flush=True);return j
 finally:
  for rel,data in protected.items():(b/'Flightline/Saved'/rel).write_bytes(data)
if not args.reuse_views:
 j=launch('Views',['-RenderOffscreen','-FlightlineCapture','-FlightlineWaterQA','-FlightlineNoMiniMap'],'water-views')
 assert j['complete'] and len(j['captures'])==64
 for row in j['captures']:
  assert row['saved'] and row['water_collection_ready'];p=b/'Flightline/Saved/Validation'/row['file'];shutil.copy2(p,O/'Views'/p.name)
 groups={}
 for row in j['captures']:groups.setdefault(row['case'],[]).append(row)
 for name,rows in groups.items():
  clocks=[x['water_clock_seconds'] for x in rows];assert max(clocks)-min(clocks)>.01 if rows[0]['animated'] else max(clocks)-min(clocks)<.000001
 j=launch('InputMap',['-RenderOffscreen','-FlightlineJoystickValidation','-FlightlineInputOwnershipQA'],'unreal-joystick',['joystick-status.png'])
 assert j['connected_samples']>100 and j['maximum_axis_ownership_error']<.0001 and j['keyboard_interference_samples']>100
 assert 'AUTOMATION_PILOT' not in (O/'InputMap/game.log').read_text(encoding='utf-8',errors='replace')
 write(O/'views-results.json',dict(passed=True,**identity,captures=64,input_samples=j['connected_samples']))
else:
 j=read(O/'views-results.json');assert j['passed'] and j['build_sha256']==identity['build_sha256'] and j['cooked_assets_sha256']==assets
if args.views_only:print('WATER_VIEWS_COMPLETE',flush=True);sys.exit(0)
kept=O/'VerifiedCandidateContainers';kept.mkdir(exist_ok=True)
for name,h in assets.items():
 p=kept/name
 if not p.exists():shutil.copy2(paks/name,p)
 assert sha(p)==h
flights={}
try:
 for name,source in [('Flight-before',base/'Flightline/Content/Paks'),('Flight-after',kept)]:
  for file in assets:shutil.copy2(source/file,paks/file)
  j=launch(name,['-FlightlineStartCity=Boston','-FlightlineCityBenchmark','-FlightlineLiveFlightBenchmark','-FlightlineLiveFlightSeconds=120','-FlightlinePacedBenchmark','-FlightlineAutomationPilot'],'unreal-live-flight-performance');flights[name]=j
  assert j['solver_ready'] and j['distance_m']>15000 and 4000<j['altitude_ft']<6000
  assert 'AUTOMATION_PILOT primary_axes=neutral' in (O/name/'game.log').read_text(encoding='utf-8',errors='replace')
finally:
 for name,h in assets.items():shutil.copy2(kept/name,paks/name);assert sha(paks/name)==h
j=flights['Flight-after'];w=j['wall_frame'];p=j.get('presentation',{});n=p.get('consecutive_intervals',0);held=p.get('held_refreshes',0)
app=w['p95_ms']<=20 and w['p99_ms']<=25;present=n>=max(1000,w['samples']*.5) and held/max(1,n+held)<=.005
ratios={k:w[k]/flights['Flight-before']['wall_frame'][k] for k in ('median_ms','p95_ms','p99_ms')};gpu_ratio=j['gpu']['p95_ms']/flights['Flight-before']['gpu']['p95_ms']
passed=not j['hitches_over_50ms'] and j['r.VSync']==1 and j['t.MaxFPS']==0 and 15.5<=w['median_ms']<=18.5 and (app or present) and w['over_33.33ms']/w['samples']<=.005 and ratios['median_ms']<=1.05 and ratios['p95_ms']<=1.05 and ratios['p99_ms']<=1.10 and gpu_ratio<=1.15
write(O/'automated-results.json',dict(passed=passed,**identity,native_passed=read(O/'Native/index.json')['succeeded'],frame_ratios=ratios,gpu_p95_ratio=gpu_ratio,flights={k:{v:j[v] for v in ['wall_frame','startup_wall_frame','gpu','game_thread_work','presentation','r.VSync','t.MaxFPS','hitches_over_50ms']} for k,j in flights.items()},protected_sha256={k:hashlib.sha256(v).hexdigest() for k,v in protected.items()},views_report='Views/report.json',physical_headset_tested=False,visual_review_pending=True))
print('WATER_PERFORMANCE',json.dumps(dict(passed=passed,ratios=ratios,gpu_p95_ratio=gpu_ratio)),flush=True);assert passed,'Inspect recorded performance; do not promote'
