"""Promote reviewed shoreline data and native mask limits; cooked assets stay identical."""
from pathlib import Path
import json,shutil,hashlib
R=Path(__file__).resolve().parents[1];O=R/'Saved/Validation/ShoreEdges-20261218';B=R/'WindowsBuild-VR-Candidate';S=R/'Saved/StagedBuilds/Windows'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,j):p.write_text(json.dumps(j,indent=2)+'\n',encoding='utf-8')
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
a=read(O/'automated-results.json');v=read(O/'visual-review.json');assert a['passed'] and v['accepted_for_promotion'];assert a['build_sha256']==v['build_sha256'];assert a['shore_index_sha256']==v['shore_index_sha256']
assert sha(B/'Flightline/Binaries/Win64/Flightline.exe')=='e9d9c648b951861599e5ed6763e96f6e43c5329371b1e1cfb52de6589890e8c3'
assert sha(S/'Flightline/Binaries/Win64/Flightline.exe')==a['build_sha256']
for name,h in a['cooked_assets_sha256'].items():assert sha(B/'Flightline/Content/Paks'/name)==h==sha(S/'Flightline/Content/Paks'/name)
for rel,h in a['protected_sha256'].items():assert sha(B/'Flightline/Saved'/rel)==h
changed=read(O/'data-result.json')['changed'];files=['Flightline/Binaries/Win64/Flightline.exe','Flightline/SceneryRuntime/Northeast/shoreline-index.json']+['Flightline/SceneryRuntime/Northeast/'+n for n in changed]
K=R/'Saved/Rollback/ShoreEdges-20261218/Playable';K.mkdir(parents=True,exist_ok=True);old={}
for rel in files+['REGIONAL-SCENERY-RELEASE.json']:
 p=K/rel;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists();shutil.copy2(B/rel,p);old[rel]=sha(p)
write(K/'identity.json',old)
index=read(S/'Flightline/SceneryRuntime/Northeast/shoreline-index.json');assert sha(S/'Flightline/SceneryRuntime/Northeast/shoreline-index.json')==a['shore_index_sha256']
for row in index['tiles']:assert sha(S/'Flightline/SceneryRuntime/Northeast'/row['file'])==row['sha256']
pending=[]
for rel in files:
 t=B/rel;p=t.with_name(t.name+'.shore-edge-update');shutil.copy2(S/rel,p);assert sha(p)==sha(S/rel);pending.append((p,t))
for p,t in pending:p.replace(t)
for rel,h in a['protected_sha256'].items():assert sha(B/'Flightline/Saved'/rel)==h
release=dict(a,update='Smooth mapped shoreline distance coverage; no temporal dither or decorative rocks',rollback=str(K.relative_to(R)),changed_shoreline_files=len(changed),unchanged_cooked_assets=True,previous_build_sha256=old[files[0]],visual_review=str((O/'visual-review.json').relative_to(R)),limitations=v['limitations'])
for p in [O/'release.json',B/'SHORE-EDGES-RELEASE.json',B/'REGIONAL-SCENERY-RELEASE.json']:write(p,release)
print('PROMOTED',release['build_sha256'])
