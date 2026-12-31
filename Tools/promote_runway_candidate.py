"""Promote executable and cooked containers together after identity-bound acceptance."""
from pathlib import Path
import hashlib,json,shutil
R=Path(__file__).resolve().parents[1];O=R/'Saved/Validation/RunwayTexture-20261218'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,j):p.write_text(json.dumps(j,indent=2)+'\n',encoding='utf-8')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
j=read(O/'automated-results.json');v=read(O/'visual-review.json')
assert j['passed'] and v['accepted_for_promotion'] and v['build_sha256']==j['build_sha256']
motion=read(R/'Saved/Validation/RunwayVisualQA-20261217/RunwayTexture-Pilot-20261218/captures-complete.json')
assert motion['build_sha256']==j['build_sha256'] and len(motion['cases'])==2
base=R/'WindowsBuild-VR-Candidate';candidate=R/'Saved/StagedBuilds/Windows'
exe='Flightline/Binaries/Win64/Flightline.exe'
assert sha(base/exe)=='10b64f6acb0e8b742d8ef76acbf25ddad148cf7dffee374e954e2ecae595810c'
assert sha(candidate/exe)==j['build_sha256']
for name,h in j['cooked_assets_sha256'].items():assert sha(candidate/'Flightline/Content/Paks'/name)==h
for rel,h in j['protected_sha256'].items():assert sha(base/'Flightline/Saved'/rel)==h
rollback=R/'Saved/Rollback/RunwayTexture-20261218/Playable';rollback.mkdir(parents=True,exist_ok=True)
files=[exe]+['Flightline/Content/Paks/'+name for name in j['cooked_assets_sha256']]
old={}
for rel in files+['REGIONAL-SCENERY-RELEASE.json','CREDITS.txt']:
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
    target=base/rel;p=target.with_name(target.name+'.runway-update');shutil.copy2(candidate/rel,p);assert sha(p)==sha(candidate/rel);pending.append((p,target))
for p,target in pending:p.replace(target)
shutil.copy2(R/'CREDITS.txt',base/'CREDITS.txt')
for rel,h in j['protected_sha256'].items():assert sha(base/'Flightline/Saved'/rel)==h
report=dict(ready_for_desktop_play=True,update='Original detailed matte runway paving, repairs, touchdown rubber and worn paint',build_sha256=j['build_sha256'],previous_build_sha256=old[exe],rollback_directory=str(rollback.relative_to(R)),cooked_assets_sha256=j['cooked_assets_sha256'],native_tests_passed=j['native_passed'],acceptance_report=str((O/'automated-results.json').relative_to(R)),visual_review=str((O/'visual-review.json').relative_to(R)),flights=j['flights'],preferences_sha256=j['protected_sha256'],physical_headset_tested=False,limitations=v['limitations'])
write(O/'release.json',report);write(base/'RUNWAY-TEXTURES-RELEASE.json',report);write(base/'REGIONAL-SCENERY-RELEASE.json',report)
p=R/'Docs/FlightGear-Parity/STATUS.json';s=read(p);s.update(updated='2026-12-18',phase='Detailed runway surfaces promoted for desktop play; existing flicker limitations remain OPEN',next='User play review; no current-build worn-headset qualification',regional_readiness_report=str((O/'release.json').relative_to(R)))
s['runway_textures']=dict(state='PROMOTED_DESKTOP',release_report=str((O/'release.json').relative_to(R)),build_sha256=j['build_sha256'],native_passed=j['native_passed']);s['current_release']=dict(binary_sha256=j['build_sha256'],report=str((O/'release.json').relative_to(R)),native_tests_passed=j['native_passed'],physical_headset_acceptance='NOT_REPEATED_THIS_BUILD',rollback=str(rollback.relative_to(R)));write(p,s)
print(json.dumps(dict(promoted=True,build_sha256=j['build_sha256'],rollback=str(rollback))),flush=True)
