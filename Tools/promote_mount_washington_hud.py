"""Promote the validated code-only regional runway stripe update with rollback."""
from pathlib import Path
import json,shutil,hashlib
R=Path(__file__).resolve().parents[1];O=R/'Saved/Validation/MountWashingtonHUD-20261218';B=R/'WindowsBuild-VR-Candidate';S=R/'Saved/StagedBuilds/Windows'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,j):p.write_text(json.dumps(j,indent=2)+'\n',encoding='utf-8')
a=read(O/'automated-results.json');v=read(O/'visual-review.json');assert a['passed'] and v['accepted_for_promotion'] and a['build_sha256']==v['build_sha256']
old=read(B/'DAYLIGHT-BRIGHTNESS-RELEASE.json');target=B/'Flightline/Binaries/Win64/Flightline.exe';source=S/'Flightline/Binaries/Win64/Flightline.exe';assert sha(target)==old['build_sha256'] and sha(source)==a['build_sha256']
for n,h in a['cooked_assets_sha256'].items():assert sha(B/'Flightline/Content/Paks'/n)==h==sha(S/'Flightline/Content/Paks'/n)
assert sha(B/'Flightline/SceneryRuntime/Northeast/shoreline-index.json')==a['shore_index_sha256']==old['shore_index_sha256']
assert sha(B/'SUMMER-TERRAIN-MANIFEST.json')==a['seasonal_index_sha256']
for tile in read(B/'SUMMER-TERRAIN-MANIFEST.json')['tiles']:assert sha(B/'Flightline'/tile['target'])==sha(S/'Flightline'/tile['target'])==tile['sha256']
for rel,h in a['protected_sha256'].items():assert sha(B/'Flightline/Saved'/rel)==h
K=R/'Saved/Rollback/MountWashingtonHUD-20261218/Playable';K.mkdir(parents=True,exist_ok=True)
for rel in ['Flightline/Binaries/Win64/Flightline.exe','REGIONAL-SCENERY-RELEASE.json']:
 p=K/rel;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists();shutil.copy2(B/rel,p)
p=target.with_suffix('.edge-update');shutil.copy2(source,p);assert sha(p)==a['build_sha256'];p.replace(target)
a.update(update='Mount Washington summit HUD navigation: true bearing, nautical miles, turn instruction and offscreen cue',rollback=str(K.relative_to(R)),previous_build_sha256=old['build_sha256'],limitations=v['limitations'])
for p in [O/'release.json',B/'MOUNT-WASHINGTON-HUD-RELEASE.json',B/'REGIONAL-SCENERY-RELEASE.json']:write(p,a)
print('PROMOTED',a['build_sha256'])
