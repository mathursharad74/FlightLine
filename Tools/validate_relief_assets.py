from pathlib import Path
import json,hashlib,math
from PIL import Image
R=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
root=R/'SceneryRuntime/Northeast';pack=R/'WindowsBuild-VR-Candidate/Flightline/SceneryRuntime/Northeast';old=R/'WindowsBuild-VR-Previous-ReliefCoast-20261215/Flightline/SceneryRuntime/Northeast';idx=json.loads((root/'index.json').read_text());checks=[]
for row in idx['tiles']:
 p=root/row['file'];assert sha(p)==row['sha256'];assert sha(old/row['file'])==row['sha256'];assert sha(root/row['landmask_file'])==row['landmask_sha256']
checks.append({'native_elevation_and_landmask_hashes_unchanged':len(idx['tiles'])})
q=json.loads((root/'terrain-quality.json').read_text())['tiles']
for row in q.values():
 e=row['peak_error_m'];assert all(math.isfinite(v) and v>=0 for v in e.values())
 for distance in [0,10000,40000,100000,150000]:
  s=1 if distance<4000 else 3 if distance<20000 else 9 if distance<60000 else 25 if distance<110000 else 75
  budget=15 if distance<35000 else 35 if distance<90000 else 60
  steps=[1,3,9,25,75]
  while e[str(s)]>budget and s>1:s=steps[steps.index(s)-1]
  assert e[str(s)]<=budget
checks.append({'quality_tiles':len(q),'sampled_distance_budgets_pass':True})
shore=json.loads((root/'shoreline-index.json').read_text());rows={tuple(x['key']):x for x in shore['tiles']}
for row in rows.values():
 p=root/row['file'];assert sha(p)==row['sha256'];im=Image.open(p);assert im.size==(1024,1024) and im.mode=='L'
for lat,lon,expect in [(42.3576,-71.0826,0),(42.3686,-71.0631,0),(42.3519,-71.01138,255),(42.30,-70.9,0)]:
 key=(math.floor(lon*8),math.floor(lat*8));im=Image.open(root/rows[key]['file']);x=min(1023,max(0,int((lon-key[0]/8)*8192)));y=min(1023,max(0,int(((key[1]+1)/8-lat)*8192)));assert im.getpixel((x,y))==expect,(lat,lon)
checks.append({'shoreline_tiles':len(rows),'charles_zakim_logan_atlantic_controls_pass':True})
count=0;digest=hashlib.sha256()
for p in sorted(root.rglob('*')):
 if p.is_file():
  rel=p.relative_to(root);h=sha(p);assert sha(pack/rel)==h,str(rel);digest.update((str(rel)+' '+h+'\n').encode());count+=1
checks.append({'staged_files_match':count,'source_tree_manifest_sha256':digest.hexdigest()})
provenance=json.loads((R/'SourceAssets/SurfaceTextures/provenance.json').read_text())
for name,h in provenance['files'].items():assert sha(R/'SourceAssets/SurfaceTextures'/name)==h
checks.append({'original_texture_hashes':len(provenance['files'])})
out=R/'Saved/Validation/ReliefCoastAsphalt-20261215/data-audit.json';out.write_text(json.dumps({'passed':True,'checks':checks},indent=2),encoding='utf-8');print(out.read_text())
