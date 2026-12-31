"""Run fresh native and rendered acceptance. Captures still require human/model inspection."""
from common import *
import time
from contextlib import nullcontext
from joystick_fixture import neutral_input
resume=os.environ.get("FLIGHTLINE_ACCEPTANCE_RESUME")=="1"
a,cfg=arguments();w=a.workspace;b=PROJECT/cfg['candidate_build'];out=PROJECT/cfg['validation_directory'];out.mkdir(parents=True,exist_ok=True)
exe=b/'Flightline/Binaries/Win64/Flightline.exe';build=read(w/'results/build.json');assert sha(exe)==build['build_sha256']
editor=Path('C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe')
native=out/'Native';native.mkdir(exist_ok=True)
native_started=time.time()
game_environment=os.environ.copy()
for variable in ('PYTHONPATH','PYTHONHOME'):game_environment.pop(variable,None)
if not (resume and (native/'index.json').exists() and (native/'index.json').stat().st_mtime>=(w/'results/build.json').stat().st_mtime):
 subprocess.run([str(editor),str(PROJECT/'Flightline.uproject'),'-unattended','-nop4','-notraceserver','-DPCVars=HomeScreen.EnableHomeScreen=0','-nohmd','-NullRHI','-nosound','-ExecCmds=Automation RunTests Flightline','-TestExit=Automation Test Queue Empty',f'-ReportExportPath={native}',f'-abslog={native/"native.log"}'],check=True,timeout=600,env=game_environment)
 assert (native/'index.json').stat().st_mtime>=native_started,'Stale native result'
else:print('REUSE_VERIFIED_NATIVE_REPORT',flush=True)
report=read(native/'index.json');assert report.get('failed',0)==0 and report.get('succeeded',0)>=38,'Native automation failed or expected test count missing'
states={x['fullTestPath']:x['state'] for x in report['tests']}
for required in ('Flightline.World.RegionalAirports','Flightline.Scenery.TownSearch','Flightline.VR.CameraAndJoystickIsolation','Flightline.Input.JoystickControlSafety','Flightline.Terrain.RegionalGeodesy','Flightline.Terrain.RegionalRenderedHeight','Flightline.Terrain.GlobalCoordinateFoundation'):
 assert states.get(required)=='Success',required
def launch(name,args,artifact,timeout=180,package=None):
 print('ACCEPTANCE_START',name,flush=True)
 package=package or b;folder=out/name;folder.mkdir(exist_ok=True);saved=package/'Flightline/Saved/Validation';start=time.time()
 change=folder/'input-change.json'
 if resume and os.environ.get('FLIGHTLINE_REUSE_PASSED_FLIGHTS')=='1' and artifact=='unreal-live-flight-performance' and all((folder/x).exists() and (folder/x).stat().st_mtime>=(w/'results/build.json').stat().st_mtime for x in ('report.json','game.log','joystick-fixture.json')) and (not change.exists() or read(change).get('resolved')):
  cached=read(folder/'report.json');fixture=read(folder/'joystick-fixture.json')
  if fixture['restored'] and cached['solver_ready'] and cached['distance_m']>15000 and 4000<=cached['altitude_ft']<=6000 and not cached['hitches_over_50ms']:
   print('REUSE_PASSED_FLIGHT',name,flush=True);return cached
 if resume and artifact!='unreal-live-flight-performance' and all((folder/x).exists() and (folder/x).stat().st_mtime>=(w/'results/build.json').stat().st_mtime for x in ('report.json','view.png','game.log')):
  print('REUSE_VERIFIED_VIEW',name,flush=True);return read(folder/'report.json')
 context=neutral_input(package,folder) if '-FlightlineLiveFlightBenchmark' in args else nullcontext()
 with context:
  subprocess.run([str(package/'Flightline/Binaries/Win64/Flightline.exe'),'-notraceserver','-nohmd','-FlightlineDesktop','-FlightlineFreeFlight','-RenderOffscreen','-unattended','-Windowed','-ResX=1920','-ResY=1080','-ForceRes',f'-abslog={folder/"game.log"}',*args],cwd=os.environ.get('TEMP',str(PROJECT)),check=True,timeout=timeout,env=game_environment)
 src=saved/(artifact+'.json');assert src.stat().st_mtime>=start,'Stale runtime result'
 raw=src.read_bytes();j=json.loads(raw.decode('utf-16' if raw[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'));write(folder/'report.json',j)
 image=saved/(artifact+'.png')
 if image.exists() and image.stat().st_mtime>=start:shutil.copy2(image,folder/'view.png')
 log=(folder/'game.log').read_text(encoding='utf-8-sig',errors='replace')
 assert not any(error in log for error in ('Fatal error:','Ensure condition failed:','Failed to compile Material')),name+' runtime/material error'
 if artifact=='unreal-live-flight-performance' and change.exists():
  issue=read(change);issue.update(resolved=True,resolution='Fresh route rerun with stable temporary input fixture; original calibration restored');write(change,issue)
 print('ACCEPTANCE_COMPLETE',name,flush=True)
 return j
views=[]
for region in ('Washington','Mansfield','Marcy'):
 name='Terrain-'+region;j=launch(name,[f'-FlightlineStartRegion={region}','-FlightlineRegionalValidation','-FlightlineWaitForTerrain'],'region-'+region,240)
 assert j['summit_rendered_height_available'] and j['remaining_queue']==0 and j['active_tiles']>0 and j['streaming_settled'],name
 # Existing approximate summit references, with20m tolerance for sampled DEM
 # and coordinate/grid offsets; this is not a survey-accuracy claim.
 assert abs(j['summit_rendered_height_m']-{'Washington':1917,'Mansfield':1339,'Marcy':1629}[region])<=20,name+' summit height regression'
 views.append({'case':name,'image_sha256':sha(out/name/'view.png'),'report_sha256':sha(out/name/'report.json')})
for query in ('CYYZ','KDTW'):
 name='Menu-'+query;j=launch(name,['-FlightlineCityMenuValidation',f'-FlightlineAirportMenu={query}'],'city-menu')
 assert j['passed'] and j['airport_search_matched'] and j['remains_paused'],name
 views.append({'case':name,'image_sha256':sha(out/name/'view.png'),'report_sha256':sha(out/name/'report.json')})
for ident in ('KBOS','CYYZ','KDTW','CYQT'):
 for night in (False,True):
  name=f'Airport-{ident}-'+('Night20mi' if night else 'Day');j=launch(name,[f'-FlightlineStartCity={ident}',f'-FlightlineAirportReview={ident}',f'-FlightlineAirportReviewMiles={20 if night else 2}',*(['-FlightlineAirportReviewNight'] if night else [])],'airport-review')
  assert j['catalogue_facilities']==read(w/'results/audit.json')['airports'] and j['lamp_instances']>0 and j['nearby_airports']>0,name
  views.append({'case':name,'image_sha256':sha(out/name/'view.png'),'report_sha256':sha(out/name/'report.json')})
for city in ('Toronto','Detroit','Quebec'):
 name='City-'+city;j=launch(name,[f'-FlightlineStartCity={city}','-FlightlineCityReview'],'city-review')
 assert j['rendered_building_parts']>100 and j['pending_tiles']==0 and j['rejected_tiles']==0,name
 views.append({'case':name,'image_sha256':sha(out/name/'view.png'),'report_sha256':sha(out/name/'report.json')})
flights=[]
baseline=launch('Baseline-Boston',['-FlightlineStartCity=Boston','-FlightlineCityBenchmark','-FlightlineLiveFlightBenchmark','-FlightlineLiveFlightSeconds=100'],'unreal-live-flight-performance',240,PROJECT/cfg['canonical_build'])
assert baseline['solver_ready'] and baseline['distance_m']>15000 and 4000<=baseline['altitude_ft']<=6000 and not baseline['hitches_over_50ms'],'Quiet baseline flight failed; investigate before comparing'
for city in ('Boston','Toronto','Detroit','CYQT'):
 name='Flight-'+city;j=launch(name,[f'-FlightlineStartCity={city}','-FlightlineCityBenchmark','-FlightlineLiveFlightBenchmark','-FlightlineLiveFlightSeconds=100'],'unreal-live-flight-performance',240)
 ok=j['solver_ready'] and j['distance_m']>15000 and 4000<=j['altitude_ft']<=6000 and not j['hitches_over_50ms']
 if city=='Boston':
  ratios={key:j['wall_frame'][key]/baseline['wall_frame'][key] for key in ('median_ms','p95_ms','p99_ms')};ok=ok and ratios['median_ms']<=1.05 and ratios['p95_ms']<=1.05 and ratios['p99_ms']<=1.10;write(out/'boston-frame-comparison.json',{'passed':ok,'ratios':ratios,'limits':{'median_ratio':1.05,'p95_ratio':1.05,'p99_ratio':1.10}})
 flights.append({'city':city,'passed':ok,'report_sha256':sha(out/name/'report.json')})
write(out/'automated-results.json',{'passed':all(x['passed'] for x in flights),'build_sha256':sha(exe),'manifest_sha256':sha(w/'runtime-manifest.json'),'views':views,'flights':flights,'release_state':'AWAITING_RENDERED_VISUAL_REVIEW','physical_headset_tested':False})
assert all(x['passed'] for x in flights),'Moving-flight acceptance failed; inspect reports before promotion'
result(w,'validate',automated_passed=True,release_state='AWAITING_RENDERED_VISUAL_REVIEW',report=str(out/'automated-results.json'),build_sha256=sha(exe))
