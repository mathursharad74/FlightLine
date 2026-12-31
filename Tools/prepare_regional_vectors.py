"""Register existing licensed MA road vectors in the geographic chart, preserving originals."""
from pathlib import Path
import json,math,hashlib
import numpy as np
from pyproj import CRS,Transformer
R=Path(__file__).resolve().parents[1];src=R/'SceneryRuntime/Massachusetts/vectors';out=R/'SceneryRuntime/Northeast/ma-vectors';out.mkdir(parents=True,exist_ok=True)
P=Transformer.from_crs(4326,CRS.from_proj4('+proj=aeqd +lat_0=42.35105816666667 +lon_0=-71.01179388888889 +ellps=WGS84 +units=m'),always_xy=True)
def project(points):
 a=np.asarray(points,dtype=np.float64);e,n=P.transform(a[:,0]/82300-71.01179388888889,(a[:,1]+800)/111320+42.35105816666667);return np.column_stack((e,n-800)).tolist()
index=json.loads((src/'roads-index.json').read_text());seen={};variants=0
for tile in index['tiles']:
 for road in json.loads((src/tile['file']).read_text())['roads']:
  key=(road['id'],road['part'])
  if key in seen:
   if road['points']!=seen[key]['points']:variants+=1
   continue
  seen[key]=road
bins={}
for road in seen.values():
 road=dict(road);road['points']=project(road['points']);a=np.array(road['points']);lo=np.floor(a.min(axis=0)/10000).astype(int);hi=np.floor(a.max(axis=0)/10000).astype(int)
 for x in range(lo[0],hi[0]+1):
  for y in range(lo[1],hi[1]+1):bins.setdefault((x,y),[]).append(road)
rows=[]
for key,roads in bins.items():
 name=f'roads/{key[0]}_{key[1]}.json';p=out/name;p.parent.mkdir(exist_ok=True);p.write_text(json.dumps({'roads':roads},separators=(',',':')));rows.append({'tile':list(key),'file':name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
(out/'roads-index.json').write_text(json.dumps({'version':1,'tile_size_m':10000,'coordinates':'WGS84 ellipsoidal AEQD centered Logan, north offset-800m','source':'Existing MassDOT road vectors, reprojected from recorded geographic origin; original source attributes retained','source_index_sha256':hashlib.sha256((src/'roads-index.json').read_bytes()).hexdigest(),'roads':len(seen),'duplicate_geometry_variants':variants,'tiles':sorted(rows,key=lambda r:r['tile'])},indent=2))
r=json.loads((src/'runway-exclusions.json').read_text())
for rw in r['runways']:rw['a'],rw['b']=project([rw['a'],rw['b']])
(out/'runway-exclusions.json').write_text(json.dumps(r))
g=json.loads((src/'ground-coverage.json').read_text());rect=[]
for x0,y0,x1,y1 in g['rectangles']:
 a=np.array(project([[x0,y0],[x0,y1],[x1,y0],[x1,y1]]));rect.append([*a.min(axis=0).tolist(),*a.max(axis=0).tolist()])
g['rectangles']=rect;g['coordinates']='AEQD bounding envelopes; actual rendered-road/terrain sampler remains authority';(out/'ground-coverage.json').write_text(json.dumps(g));print('REGIONAL_ROADS',len(seen),'roads',len(rows),'tiles','variant_duplicates',variants,flush=True)
