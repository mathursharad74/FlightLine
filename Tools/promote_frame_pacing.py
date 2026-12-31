"""Promote verified desktop pacing and streaming optimization, retaining rollback."""
from pathlib import Path
import json,hashlib,shutil
R=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,j):p.write_text(json.dumps(j,indent=2)+'\n',encoding='utf-8')
def main():
 out=R/'Saved/Validation/FramePacing-20261217';j=read(out/'Selected/automated-results.json');assert j['passed'] and read(out/'Selected/visual-review.json')['accepted_for_promotion']
 b=R/'WindowsBuild-VR-Candidate';exe=b/'Flightline/Binaries/Win64/Flightline.exe';old=sha(exe)
 assert old==j['previous_build_sha256']=='0e7bcfa04f6fa479deaf3fb81330717d02539752048563d9087efdb22d1f8bda'
 assert sha(R/'Binaries/Win64/Flightline.exe')==j['build_sha256']
 for n,h in j['cooked_assets_sha256'].items():assert sha(b/'Flightline/Content/Paks'/n)==h
 protected={p:sha(b/'Flightline/Saved'/p) for p in ['Controls/Logitech046D-C215-center.txt','Flightline/session-v1.json','Config/Windows/GameUserSettings.ini']}
 rollback=R/'Saved/Rollback/FramePacing-20261217';rollback.mkdir(parents=True,exist_ok=False)
 for rel in ['Flightline/Binaries/Win64/Flightline.exe','REGIONAL-SCENERY-RELEASE.json','Flightline/Saved/Config/Windows/GameUserSettings.ini']:
  p=rollback/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(b/rel,p)
 p=exe.with_suffix('.pacing-update');shutil.copy2(R/'Binaries/Win64/Flightline.exe',p);assert sha(p)==j['build_sha256'];p.replace(exe)
 for p,h in protected.items():assert sha(b/'Flightline/Saved'/p)==h
 report=dict(ready_for_desktop_play=True,update='Display-synchronized desktop pacing and lower background scenery work',build_sha256=sha(exe),previous_build_sha256=old,rollback_directory=str(rollback.relative_to(R)),native_tests_passed=j['native_succeeded'],acceptance_report='Saved/Validation/FramePacing-20261217/Selected/automated-results.json',vsync=True,software_fps_limit=0,pacing='Display refresh controls cadence; no competing software limiter. Existing VR quality/pacing policy unchanged.',desktop_density_work_budget_max_ms=13.5,texture_filter='Satellite/map color composited at first retained mip; source files, geometry, masks and photographic pixels unchanged',flights=j['flights'],terrain_preparation=j['terrain_preparation'],cooked_assets_unchanged=j['cooked_assets_sha256'],preferences_before_sha256=protected,performance_preferences_change='Normal desktop launch saves VSync enabled and software frame limit0; resolution, calibration and session retained',physical_headset_tested=False,limitations=['Observed one35ms application frame in selected120second flight; no universal stutter-free claim.','DXGI samples have documented multi-monitor/driver limitations; skipped samples are not assumed perfect.','Existing visual flicker/scenery-detail limitations remain; no current-build worn-headset acceptance.'])
 write(out/'release.json',report);write(b/'FRAME-PACING-RELEASE.json',report);write(b/'REGIONAL-SCENERY-RELEASE.json',report)
 p=R/'Docs/FlightGear-Parity/STATUS.json';s=read(p);s['phase']='Desktop VSync-only frame pacing and terrain background-work reduction promoted; visual flicker remains OPEN';s['regional_readiness_report']='Saved/Validation/FramePacing-20261217/release.json';s['frame_pacing']=dict(state='PROMOTED_DESKTOP',release_report='Saved/Validation/FramePacing-20261217/release.json',build_sha256=sha(exe),native_passed=j['native_succeeded']);write(p,s)
 print(json.dumps(dict(promoted=True,build_sha256=sha(exe),rollback=str(rollback))),flush=True)
if __name__=='__main__':main()
