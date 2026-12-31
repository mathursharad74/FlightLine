"""Reproject already-licensed MassGIS2023 imagery onto geographic terrain tiles.
Retains real coverage alpha; no imagery invented outside existing source coverage.
"""
import json,math,hashlib
from pathlib import Path
from functools import lru_cache
from PIL import Image
R=Path(__file__).resolve().parents[1];old=R/'SceneryRuntime/Massachusetts/imagery';out=R/'SceneryRuntime/Northeast/imagery';out.mkdir(parents=True,exist_ok=True)
rows=json.loads((old/'index.json').read_text())['tiles'];index={tuple(r['tile']):r for r in rows}
@lru_cache(maxsize=16)
def load(key):
 r=index[key];im=Image.open(old/r['file']).convert('RGBA');coverage=Image.open(old/r['coverage_file']).convert('L');
 if coverage.size!=im.size:coverage=coverage.resize(im.size,Image.Resampling.NEAREST)
 im.putalpha(coverage);return im
manifest=json.loads((R/'SceneryRuntime/Northeast/index.json').read_text());done=[];W=1024
for row in manifest['tiles']:
 if 'MA' not in row['states']:continue
 x,y=row['key'];west,south,east,north=row['bounds_deg'];p=out/f'{x}_{y}.png'
 if p.exists():continue
 e0=(west+71.01179388888889)*82300;e1=(east+71.01179388888889)*82300;n0=(south-42.35105816666667)*111320-800;n1=(north-42.35105816666667)*111320-800
 canvas=Image.new('RGBA',(W,W));used=0
 for ix in range(math.floor(e0/10000),math.floor(e1/10000)+1):
  for iy in range(math.floor(n0/10000),math.floor(n1/10000)+1):
   if (ix,iy) not in index:continue
   im=load((ix,iy));sx=im.width/10000;sy=im.height/10000
   affine=((e1-e0)/W*sx,0,(e0-ix*10000)*sx,0,(n1-n0)/W*sy,((iy+1)*10000-n1)*sy)
   layer=im.transform((W,W),Image.Transform.AFFINE,affine,Image.Resampling.BILINEAR);canvas.alpha_composite(layer);used+=1
 if used:
  canvas.save(p,optimize=True);done.append({'key':row['key'],'file':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'sources':used})
 if len(done)%25==0:print('Imagery '+str(len(done)),flush=True)
(out/'provenance.json').write_text(json.dumps({'source':'Existing MassGIS2023 orthophotography; same source license/credits as Massachusetts pack','output':'1024px/.125degree, real coverage alpha; no fabricated photos','new_tiles':done},indent=2));print('IMAGERY_READY',len(list(out.glob('*.png'))),flush=True)
