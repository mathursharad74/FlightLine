"""Published-package smoke with real USB input; no diagnostic pilot or calibration."""
from pathlib import Path
import os,json,hashlib,subprocess,shutil,time
R=Path(__file__).resolve().parents[1];B=R/'WindowsBuild-VR-Candidate';O=R/'Saved/Validation/F16SupersonicCalibration-20261218/Input';O.mkdir(exist_ok=True)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
release=json.loads((R/'Saved/Validation/DaylightLift-20261218/release.json').read_text(encoding='utf-8'));exe=B/'Flightline/Binaries/Win64/Flightline.exe';assert sha(exe)==release['build_sha256']
assert sha(B/'Flightline/SceneryRuntime/Northeast/shoreline-index.json')==release['shore_index_sha256']
assert sha(B/'SUMMER-TERRAIN-MANIFEST.json')==release['seasonal_index_sha256']
for tile in json.loads((B/'SUMMER-TERRAIN-MANIFEST.json').read_text())['tiles']:assert sha(B/'Flightline'/tile['target'])==tile['sha256']
for name,h in release['cooked_assets_sha256'].items():assert sha(B/'Flightline/Content/Paks'/name)==h
protected={x:(B/'Flightline/Saved'/x).read_bytes() for x in ['Controls/Logitech046D-C215-center.txt','Flightline/session-v1.json','Config/Windows/GameUserSettings.ini']}
env=os.environ.copy()
for k in ('PYTHONHOME','PYTHONPATH'):env.pop(k,None)
start=time.time()
with (O/'process.log').open('w',encoding='utf-8') as log:subprocess.run([str(exe),'-notraceserver','-nohmd','-FlightlineDesktop','-FlightlineFreeFlight','-unattended','-Windowed','-RenderOffscreen','-ResX=1280','-ResY=720','-ForceRes','-FlightlineJoystickValidation','-FlightlineInputOwnershipQA',f'-abslog={O}/game.log'],cwd=os.environ['TEMP'],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=100,check=True)
p=B/'Flightline/Saved/Validation/unreal-joystick.json';assert p.stat().st_mtime>=start;raw=p.read_bytes();j=json.loads(raw.decode('utf-16' if raw[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'));shutil.copy2(p,O/'joystick-report.json');shutil.copy2(p.parent/'joystick-status.png',O/'view.png')
assert all(abs(j[k])<.001 for k in ['roll_minimum','roll_maximum','pitch_minimum','pitch_maximum','rudder_minimum','rudder_maximum'])
assert j['solver_ready'] and j['paused'] and j['connected_samples']>100 and j['maximum_axis_ownership_error']<.0001 and j['map_drawn_frames']>100
text=(O/'game.log').read_text(encoding='utf-8',errors='replace');assert 'AUTOMATION_PILOT' not in text and 'DESKTOP_PACING vsync=1' in text and 'WATER_APPEARANCE ready=1' in text
assert 'SCENE_LIGHTING daytime_EV=12.15' in text
assert 'decorative_rocks=disabled' in text and 'COASTAL_ROCKS instances=' not in text
assert not any(x in text for x in ('Fatal error:','Failed to compile Material','Ensure condition failed:'))
for rel,data in protected.items():assert (B/'Flightline/Saved'/rel).read_bytes()==data
report=dict(passed=True,build_sha256=sha(exe),cooked_assets_sha256=release['cooked_assets_sha256'],connected_samples=j['connected_samples'],primary_axis_ownership_error=j['maximum_axis_ownership_error'],roll_range=[j['roll_minimum'],j['roll_maximum']],pitch_range=[j['pitch_minimum'],j['pitch_maximum']],rudder_range=[j['rudder_minimum'],j['rudder_maximum']],calibration_and_preferences_preserved=True,automation_pilot_absent=True,water_collection_ready=True,paused=j['paused'])
(O/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(report),flush=True)
