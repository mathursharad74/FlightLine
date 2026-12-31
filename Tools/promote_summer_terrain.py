"""Promote reviewed classified summer imagery; native/cooked assets remain identical."""
from pathlib import Path
import json,shutil,hashlib
R=Path(__file__).resolve().parents[1];O=R/'Saved/Validation/SummerTerrain-20261218';B=R/'WindowsBuild-VR-Candidate';S=R/'Saved/StagedBuilds/Windows';D=R/'SceneryRuntime/SeasonalTerrain'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,j):p.write_text(json.dumps(j,indent=2)+'\n',encoding='utf-8')
a=read(O/'automated-results.json');v=read(O/'visual-review.json');data=read(D/'index.json');assert a['passed'] and v['accepted_for_promotion'] and a['seasonal_index_sha256']==v['seasonal_index_sha256']==sha(D/'index.json')
assert sha(B/'Flightline/Binaries/Win64/Flightline.exe')==sha(S/'Flightline/Binaries/Win64/Flightline.exe')==a['build_sha256']
for n,h in a['cooked_assets_sha256'].items():assert sha(B/'Flightline/Content/Paks'/n)==h==sha(S/'Flightline/Content/Paks'/n)
for rel,h in a['protected_sha256'].items():assert sha(B/'Flightline/Saved'/rel)==h
K=R/'Saved/Rollback/SummerTerrain-20261218/Playable';K.mkdir(parents=True,exist_ok=True);old={}
for t in data['tiles']:
 target=B/'Flightline'/t['target'];source=S/'Flightline'/t['target'];assert sha(target)==t['source_sha256'] and sha(source)==t['sha256'];p=K/'Flightline'/t['target'];p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists();shutil.copy2(target,p);old[str(p.relative_to(K))]=sha(p)
assert not (K/'REGIONAL-SCENERY-RELEASE.json').exists();shutil.copy2(B/'REGIONAL-SCENERY-RELEASE.json',K/'REGIONAL-SCENERY-RELEASE.json');write(K/'identity.json',old)
for t in data['tiles']:
 target=B/'Flightline'/t['target'];temp=target.with_suffix('.summer-update');shutil.copy2(S/'Flightline'/t['target'],temp);assert sha(temp)==t['sha256'];temp.replace(target)
shutil.copy2(D/'index.json',B/'SUMMER-TERRAIN-MANIFEST.json')
a.update(update='MassGIS-classified summer vegetation colors, original source textures retained offline',rollback=str(K.relative_to(R)),changed_imagery_tiles=len(data['tiles']),unchanged_native_binary=True,unchanged_cooked_assets=True,limitations=v['limitations'])
for p in [O/'release.json',B/'SUMMER-TERRAIN-RELEASE.json',B/'REGIONAL-SCENERY-RELEASE.json']:write(p,a)
print('PROMOTED_SUMMER',len(data['tiles']),flush=True)
