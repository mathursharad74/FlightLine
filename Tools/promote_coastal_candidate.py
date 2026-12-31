"""Publish reviewed coast code/materials/data atomically per file with rollback."""
from pathlib import Path
import json,hashlib,shutil
R=Path(__file__).resolve().parents[1];O=R/'Saved/Validation/CoastalSurfaces-20261218';B=R/'WindowsBuild-VR-Candidate';S=R/'Saved/StagedBuilds/Windows'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,j):p.write_text(json.dumps(j,indent=2)+'\n',encoding='utf-8')
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
a=read(O/'automated-results.json');v=read(O/'visual-review.json');assert a['passed'] and v['accepted_for_promotion'];assert a['build_sha256']==v['build_sha256'];assert a['cooked_assets_sha256']==v['cooked_assets_sha256']
assert sha(B/'Flightline/Binaries/Win64/Flightline.exe')=='ae626d31f51a04cee3df4ac27a47254352a870040e9f87617a9c717951ec4aef'
assert sha(S/'Flightline/Binaries/Win64/Flightline.exe')==a['build_sha256']
for name,h in a['cooked_assets_sha256'].items():assert sha(S/'Flightline/Content/Paks'/name)==h
for rel,h in a['protected_sha256'].items():assert sha(B/'Flightline/Saved'/rel)==h
K=R/'Saved/Rollback/CoastalSurfaces-20261218/Playable';K.mkdir(parents=True,exist_ok=True)
files=['Flightline/Binaries/Win64/Flightline.exe']+['Flightline/Content/Paks/'+n for n in a['cooked_assets_sha256']];old={}
for rel in files+['REGIONAL-SCENERY-RELEASE.json','CREDITS.txt','Flightline/CREDITS.txt']:
 p=K/rel;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists();shutil.copy2(B/rel,p);old[rel]=sha(p)
write(K/'identity.json',old)
coast=B/'Flightline/SceneryRuntime/CoastalSurfaces';assert not coast.exists();shutil.copytree(S/'Flightline/SceneryRuntime/CoastalSurfaces',coast)
assert sha(coast/'index.json')==a['coastal_index_sha256']
pending=[]
for rel in files:
 t=B/rel;p=t.with_name(t.name+'.coastal-update');shutil.copy2(S/rel,p);assert sha(p)==sha(S/rel);pending.append((p,t))
for p,t in pending:p.replace(t)
for p in [B/'CREDITS.txt',B/'Flightline/CREDITS.txt']:shutil.copy2(R/'CREDITS.txt',p)
for rel,h in a['protected_sha256'].items():assert sha(B/'Flightline/Saved'/rel)==h
release=dict(a,update='Mapped Massachusetts beach/dune surfaces and damp shoreline edges; no decorative rocks or pebbles',previous_build_sha256=old[files[0]],rollback=str(K.relative_to(R)),visual_review=str((O/'visual-review.json').relative_to(R)),physical_headset_tested=False,limitations=v['limitations'],rollback_note='Restore replaced files from rollback; the new CoastalSurfaces loose folder is inert with the old executable and may remain.')
for p in [O/'release.json',B/'COASTAL-SURFACES-RELEASE.json',B/'REGIONAL-SCENERY-RELEASE.json']:write(p,release)
print('PROMOTED',release['build_sha256'])
