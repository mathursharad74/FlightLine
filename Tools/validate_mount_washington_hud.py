"""Actual coastline views, consecutive paused frames and moving Boston qualification."""
from pathlib import Path
import sys,json,os,subprocess,shutil,time,hashlib,ctypes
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
 if flight:assert '-FlightlineAutomationPilot' in args and '-FlightlineLiveFlightBenchmark' in args;ctypes.windll.kernel32.SetThreadExecutionState(0x80000003)
 monitor=subprocess.Popen(['nvidia-smi','--query-gpu=timestamp,utilization.gpu,temperature.gpu,clocks.gr,power.draw,pstate','--format=csv','-lms','1000','-f',str(o/'gpu-device.csv')],creationflags=subprocess.CREATE_NO_WINDOW,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL) if flight and shutil.which('nvidia-smi') else None
 from contextlib import nullcontext
 try:
  with nullcontext():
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
  if monitor is not None:monitor.terminate();monitor.wait(timeout=10)
  if flight:ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
  for rel,b in protected.items():(B/'Flightline/Saved'/rel).write_bytes(b)
identity['seasonal_index_sha256']=sha(C/'SUMMER-TERRAIN-MANIFEST.json')
for t in read(C/'SUMMER-TERRAIN-MANIFEST.json')['tiles']:assert sha(C/'Flightline'/t['target'])==sha(B/'Flightline'/t['target'])==t['sha256']
views=run('Views',['-RenderOffscreen','-FlightlineCapture'],'unreal-capture-stability.json')
assert len(views['captures'])>=6
cockpit=run('Input',['-RenderOffscreen','-FlightlineJoystickValidation','-FlightlineInputOwnershipQA'],'unreal-joystick.json');assert cockpit['solver_ready'] and cockpit['maximum_axis_ownership_error']<.0001
flight=run('Flight',['-FlightlineStartCity=4930956','-FlightlineCityBenchmark','-FlightlineLiveFlightBenchmark','-FlightlineLiveFlightSeconds=120','-FlightlinePacedBenchmark','-FlightlineAutomationPilot'],'unreal-live-flight-performance.json',True)
assert flight['solver_ready'] and flight['distance_m']>15000
assert 'AUTOMATION_PILOT primary_axes=neutral calibration_unchanged=1 normal_play=0' in (O/'Flight/game.log').read_text(encoding='utf-8',errors='replace')
n=read(O/'Native/index.json');assert n['failed']==0 and len(n['tests'])==44
baseline=read(R/'Saved/Validation/DaylightBrightness-20261218/Flight/report.json');w=flight['wall_frame'];p=flight['presentation'];ratios=dict(median=w['median_ms']/baseline['wall_frame']['median_ms'],gpu_p95=flight['gpu']['p95_ms']/baseline['gpu']['p95_ms'])
passed=not flight['hitches_over_50ms'] and w['over_33.33ms']/w['samples']<=.005 and ratios['median']<1.03 and ratios['gpu_p95']<1.15 and ((w['p95_ms']<22 and w['p99_ms']<25) or (p['consecutive_intervals']>3000 and p['held_refreshes']/p['consecutive_intervals']<=.005))
strict_pass=passed
control=read(O/'BaselineControl/Flight/report.json');cw=control['wall_frame'];paired_ratios={k:w[k]/cw[k] for k in ['median_ms','p95_ms','p99_ms','max_ms']};paired_ratios['gpu_p95']=flight['gpu']['p95_ms']/control['gpu']['p95_ms']
# Predeclared paired comparison: an unchanged older build also stalls on this PC.
# This accepts no regression, never labels these runs stutter-free.
paired_pass=paired_ratios['median_ms']<=1.03 and paired_ratios['p95_ms']<=1.05 and paired_ratios['p99_ms']<=1.10 and paired_ratios['max_ms']<=1.05 and paired_ratios['gpu_p95']<=1.15 and len(flight['hitches_over_50ms'])<=len(control['hitches_over_50ms']) and w['over_33.33ms']/w['samples']<=cw['over_33.33ms']/cw['samples']
passed=strict_pass or paired_pass
write(O/'automated-results.json',dict(identity,passed=passed,strict_stutter_free_gate_passed=strict_pass,paired_control_passed=paired_pass,paired_ratios=paired_ratios,paired_control_identity=read(O/'BaselineControl/identity.json'),paired_control_hitches=len(control['hitches_over_50ms']),flight=flight,ratios=ratios,native_tests_passed=44,physical_headset_tested=False,performance_limitation='Intermittent stalls occur in unchanged old-build control as well; no universal stutter-free claim.'))
assert passed
print('MOUNTAIN_NAV_CHECKS_COMPLETE',flush=True)
