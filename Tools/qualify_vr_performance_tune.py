from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[1];O=R/'Saved/Validation/VRPerformanceTune-20261219';B=R/'WindowsBuild-VR-Candidate';S=R/'Saved/StagedBuilds/Windows'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
j=read(O/'MovingVR/unreal-vr-session.json');base=read(R/'Saved/Validation/VRFrameRate-20261219/WornBaseline/unreal-vr-session.json');n=read(O/'Native/index.json')
assert n['failed']==0 and len(n['tests'])==45 and all(t['state']=='Success' for t in n['tests'])
assert j['tracked_focus_ready'] and j['focused_unpaused_samples']>1000 and j['joystick_connected'] and not j['paused']
assert j['focused_wall_frame']['median_ms']<20 and j['focused_wall_frame']['p95_ms']<base['focused_wall_frame']['p95_ms'] and j['app_rhi_gpu_frame']['p95_ms']<base['app_rhi_gpu_frame']['p95_ms']
a=read(B/'GUIDE-ALTITUDE-RELEASE.json');a['build_sha256']=sha(S/'Flightline/Binaries/Win64/Flightline.exe');assert a['build_sha256']==sha(R/'Binaries/Win64/Flightline.exe')
for name,h in a['cooked_assets_sha256'].items():assert sha(S/'Flightline/Content/Paks'/name)==h==sha(B/'Flightline/Content/Paks'/name)
for rel,h in a['protected_sha256'].items():assert sha(B/'Flightline/Saved'/rel)==h
a.update(passed=True,native_tests_passed=45,vr_report='Saved/Validation/VRPerformanceTune-20261219/MovingVR/unreal-vr-session.json',scope='Focused tracked automated moving flight; neutral diagnostic inputs, normal physical controls verified by separate smoke. App timings are not compositor or USB transport qualification.',performance=j)
(O/'automated-results.json').write_text(json.dumps(a,indent=2)+'\n',encoding='utf-8')
print('MOVING_VR_QUALIFIED',j['focused_wall_frame'],j['app_rhi_gpu_frame'])
