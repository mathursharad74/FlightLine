"""Promote accepted code-only lighting/map/input update with rollback and preferences preserved."""
from pathlib import Path
import json,hashlib,shutil
R=Path(__file__).resolve().parents[1]
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,j):p.write_text(json.dumps(j,indent=2)+'\n',encoding='utf-8')
def main():
 out=R/'Saved/Validation/LightingMapInput-20261217';a=read(out/'Accepted/automated-results.json');v=read(out/'Accepted/visual-review.json')
 assert a['passed'] and v['accepted_for_promotion']
 assert sha(R/'Binaries/Win64/Flightline.exe')==a['build_sha256']
 b=R/'WindowsBuild-VR-Candidate';exe=b/'Flightline/Binaries/Win64/Flightline.exe';old=sha(exe)
 assert old==a['base_build_sha256']=='c10ce203fab6ec96181dbd2e10e4362010ccbb111c5e17fd5f329359ae6a179a'
 for name,h in a['cooked_assets_sha256'].items():assert sha(b/'Flightline/Content/Paks'/name)==h
 assert sha(b/'Flightline/SceneryRuntime/TerrainColor/index.json')==a['terrain_color_index_sha256']
 protected={p:sha(b/'Flightline/Saved'/p) for p in ['Controls/Logitech046D-C215-center.txt','Flightline/session-v1.json','Config/Windows/GameUserSettings.ini']}
 rollback=R/'Saved/Rollback/LightingMapInput-20261217';rollback.mkdir(parents=True,exist_ok=False)
 for rel in ['Flightline/Binaries/Win64/Flightline.exe','REGIONAL-SCENERY-RELEASE.json']:
  dst=rollback/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(b/rel,dst)
 temp=exe.with_suffix('.lmi-update');shutil.copy2(R/'Binaries/Win64/Flightline.exe',temp);assert sha(temp)==a['build_sha256'];temp.replace(exe)
 for p,h in protected.items():assert sha(b/'Flightline/Saved'/p)==h
 j=dict(ready_for_desktop_play=True,update='Balanced daylight, offline position map and joystick primary-axis ownership',build_sha256=sha(exe),previous_build_sha256=old,rollback_directory=str(rollback.relative_to(R)),native_tests_passed=a['native_succeeded'],acceptance_report='Saved/Validation/LightingMapInput-20261217/Accepted/automated-results.json',visual_review='Saved/Validation/LightingMapInput-20261217/Accepted/visual-review.json',daylight_EV=13,cached_lighting_EV=8,white_balance_kelvin=6500,map='North-up18km desktop map; local photography/satellite tiles, ownship heading, coordinates and nearby place;5Hz bounded background tile preparation, no scene capture or network requests',controls='Valid fresh joystick exclusively owns pitch/roll/yaw; keyboard fallback retained when disconnected; existing calibration and throttle pickup preserved',input_injection=read(out/'Accepted/InputMap/report.json'),neutral_physics_baseline='Saved/Validation/LightingMapInput-20261217/neutral-physics-baseline.json',cooked_assets_unchanged=a['cooked_assets_sha256'],terrain_color_index_sha256=a['terrain_color_index_sha256'],protected_preferences_sha256=protected,flights=a['flights'],frame_ratios=a['frame_ratios'],physical_headset_tested=False,limitations=['Historical/coarse imagery and existing schematic buildings, photo coverage transitions and coastline/drainage artifacts remain.','No artifact-free or exact radiometric match claim; source photographs retain seasonal browns.','Map is a desktop overlay; no new worn-headset acceptance.','Separate nose/HUD/shadow flicker investigation remains OPEN. Natural wind/physics and physical stick movement are not disabled.'])
 # Detailed trace stays in its own evidence file; keep published release metadata compact.
 q=j['input_injection'];j['input_injection']={k:q[k] for k in ['connected_samples','keyboard_interference_samples','maximum_axis_ownership_error','map_cached_tiles','map_drawn_frames']}
 write(out/'release.json',j);write(b/'LIGHTING-MAP-INPUT-RELEASE.json',j);write(b/'REGIONAL-SCENERY-RELEASE.json',j)
 p=R/'Docs/FlightGear-Parity/STATUS.json';s=read(p);s['phase']='Balanced daylight, top-right offline map and joystick axis ownership promoted after packaged acceptance; separate flicker investigation remains OPEN';s['regional_readiness_report']='Saved/Validation/LightingMapInput-20261217/release.json';s['lighting_map_input'].update(state='PROMOTED_DESKTOP',playable_release_changed=True,native_passed=a['native_succeeded'],release_report='Saved/Validation/LightingMapInput-20261217/release.json',build_sha256=sha(exe));write(p,s)
 print(json.dumps({'promoted':True,'build_sha256':sha(exe),'preferences_preserved':True,'rollback':str(rollback)}),flush=True)
if __name__=='__main__':main()
