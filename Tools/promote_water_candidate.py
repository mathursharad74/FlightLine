"""Promote actual reviewed water materials and code together, retaining the runway release."""
from pathlib import Path
import hashlib,json,shutil
R=Path(__file__).resolve().parents[1];O=R/'Saved/Validation/Water-20261218'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,j):p.write_text(json.dumps(j,indent=2)+'\n',encoding='utf-8')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
j=read(O/'automated-results.json');v=read(O/'visual-review.json')
assert j['passed'] and v['accepted_for_promotion'] and v['build_sha256']==j['build_sha256']
views=read(O/'Views/report.json');assert views['complete'] and len(views['captures'])==64
assert views['_qa_build_sha256']==j['build_sha256'] and views['_qa_assets_sha256']==j['cooked_assets_sha256']
assert v['cooked_assets_sha256']==j['cooked_assets_sha256']
base=R/'WindowsBuild-VR-Candidate';candidate=R/'Saved/StagedBuilds/Windows'
exe='Flightline/Binaries/Win64/Flightline.exe'
assert sha(base/exe)=='e3e3e210b4c2dfc22f7780128e95b42519789d3d9c812b4b1c8ecbd0ec01b3d7'
assert sha(candidate/exe)==j['build_sha256']
for name,h in j['cooked_assets_sha256'].items():assert sha(candidate/'Flightline/Content/Paks'/name)==h
for rel,h in j['protected_sha256'].items():assert sha(base/'Flightline/Saved'/rel)==h
rollback=R/'Saved/Rollback/Water-20261218/Playable';rollback.mkdir(parents=True,exist_ok=True)
files=[exe]+['Flightline/Content/Paks/'+name for name in j['cooked_assets_sha256']]
old={}
for rel in files+['REGIONAL-SCENERY-RELEASE.json','CREDITS.txt','Flightline/CREDITS.txt']:
    p=rollback/rel;p.parent.mkdir(parents=True,exist_ok=True)
    if not (base/rel).exists():
        assert rel=='CREDITS.txt';old[rel]=None;continue
    if p.exists():assert sha(p)==sha(base/rel),'Rollback collision: '+rel
    else:shutil.copy2(base/rel,p)
    old[rel]=sha(p)
write(rollback/'identity.json',old)
# Prepare all verified replacements before changing any published file.
pending=[]
for rel in files:
    target=base/rel;p=target.with_name(target.name+'.water-update');shutil.copy2(candidate/rel,p);assert sha(p)==sha(candidate/rel);pending.append((p,target))
for p,target in pending:p.replace(target)
shutil.copy2(R/'CREDITS.txt',base/'CREDITS.txt');shutil.copy2(R/'CREDITS.txt',base/'Flightline/CREDITS.txt')
for rel,h in j['protected_sha256'].items():assert sha(base/'Flightline/Saved'/rel)==h
report=dict(ready_for_desktop_play=True,update='Filtered wind-driven ripples with environment sky and scene-sun reflections',build_sha256=j['build_sha256'],previous_build_sha256=old[exe],rollback_directory=str(rollback.relative_to(R)),cooked_assets_sha256=j['cooked_assets_sha256'],native_tests_passed=j['native_passed'],acceptance_report=str((O/'automated-results.json').relative_to(R)),visual_review=str((O/'visual-review.json').relative_to(R)),flights=j['flights'],preferences_sha256=j['protected_sha256'],physical_headset_tested=False,limitations=v['limitations'])
write(O/'release.json',report);write(base/'WATER-RELEASE.json',report);write(base/'REGIONAL-SCENERY-RELEASE.json',report)
p=R/'Docs/FlightGear-Parity/STATUS.json';s=read(p);s.update(updated='2026-12-18',phase='Filtered water ripples/environment reflections promoted for desktop; full-scene and physical VR limitations remain OPEN',next='User play review; no current-build worn-headset qualification',regional_readiness_report=str((O/'release.json').relative_to(R)))
s['water_appearance']=dict(state='PROMOTED_DESKTOP',release_report=str((O/'release.json').relative_to(R)),build_sha256=j['build_sha256'],native_passed=j['native_passed']);s['current_release']=dict(binary_sha256=j['build_sha256'],report=str((O/'release.json').relative_to(R)),native_tests_passed=j['native_passed'],physical_headset_acceptance='NOT_REPEATED_THIS_BUILD',rollback=str(rollback.relative_to(R)));write(p,s)
print(json.dumps(dict(promoted=True,build_sha256=j['build_sha256'],rollback=str(rollback))),flush=True)
