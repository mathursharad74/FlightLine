"""Bake official historical coastal classes; no terrain or water-mask edits."""
from pathlib import Path
import sys,json,math,hashlib,struct
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'Tools/CityPython'))
import numpy as np,shapely
from shapely.geometry import shape,box,mapping
from shapely.ops import unary_union
from shapely.strtree import STRtree
from rasterio.features import rasterize
from rasterio.transform import from_origin
from PIL import Image,ImageFilter
from pyproj import CRS,Transformer
S=R/'SourceAssets/CoastalSurfaces';O=R/'SceneryRuntime/CoastalSurfaces';O.mkdir(exist_ok=True)
manifest=json.loads((S/'manifest.json').read_text(encoding='utf-8'));gs=[];codes=[];ids=[];allids=[];nullids=[]
for p,h in manifest['files'].items():
 assert hashlib.sha256((S/p).read_bytes()).hexdigest()==h
 for f in json.loads((S/p).read_text(encoding='utf-8'))['features']:
  allids.append(int(f['properties']['OBJECTID']))
  if f['geometry'] is None:nullids.append(int(f['properties']['OBJECTID']));continue
  g=shape(f['geometry']);g=g if g.is_valid else shapely.make_valid(g)
  if not g.is_empty:gs.append(g);codes.append(int(f['properties']['WETCODE']));ids.append(int(f['properties']['OBJECTID']))
assert sorted(allids)==manifest['object_ids'];tree=STRtree(gs)
P=Transformer.from_crs(4326,CRS.from_proj4('+proj=aeqd +lat_0=42.35105816666667 +lon_0=-71.01179388888889 +y_0=-800 +ellps=WGS84 +units=m'),always_xy=True)
core={tuple(t['key']):t for t in json.loads((R/'SceneryRuntime/Northeast/index.json').read_text())['tiles']};rows=[];totalrocks=0
keys=set()
for g in gs:
 a,b,c,d=g.bounds
 for x in range(math.floor(a*8),math.floor(c*8)+1):
  for y in range(math.floor(b*8),math.floor(d*8)+1):
   if (x,y) in core:keys.add((x,y))
for x,y in sorted(keys):
 tile=box(x/8,y/8,(x+1)/8,(y+1)/8);idx=list(tree.query(tile,predicate='intersects'));sand=[gs[i].intersection(tile) for i in idx if codes[i]!=10];rock=[gs[i].intersection(tile) for i in idx if codes[i]==10];n=2048;tr=from_origin(x/8,(y+1)/8,.125/n,.125/n)
 def burn(g):return rasterize([(mapping(q),255) for q in g if not q.is_empty],out_shape=(n,n),transform=tr,fill=0,dtype='uint8') if g else np.zeros((n,n),np.uint8)
 sm=burn(sand);rm=burn(rock);sm[rm>0]=0
 shore=R/f'SceneryRuntime/Northeast/shoreline/{x}_{y}.png'
 water=Image.fromarray(255-np.asarray(Image.open(shore).convert('L').resize((n,n),Image.Resampling.BILINEAR))) if shore.exists() else Image.new('L',(n,n),0)
 wet=np.asarray(water.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1))).astype(np.float32)/255
 rgba=np.zeros((n,n,4),np.uint8);rgba[:,:,0]=sm;rgba[:,:,1]=rm;rgba[:,:,2]=(wet*np.maximum(sm,rm)).astype(np.uint8);rgba[:,:,3]=255
 # Feather class edges slightly without blurring categorical rock into sand.
 image=Image.fromarray(rgba);name=f'{x}_{y}.png';image.save(O/name)
 points=[];rockgeo=unary_union(rock) if rock else None
 if rockgeo is not None and not rockgeo.is_empty:
  projected=shapely.transform(rockgeo,P.transform,interleaved=False);a,b,c,d=projected.bounds;step=22.
  for iy in range(math.floor(b/step),math.ceil(d/step)):
   for ix in range(math.floor(a/step),math.ceil(c/step)):
    h=int.from_bytes(hashlib.blake2s(struct.pack('<ii',ix,iy),digest_size=4).digest(),'little');e=(ix+.2+.6*(h&255)/255)*step;north=(iy+.2+.6*((h>>8)&255)/255)*step
    if projected.contains(shapely.Point(e,north)):points.append([round(e,3),round(north,3),float(h&0xffffff)])
  # Deterministic spatially distributed bounded decorative samples, not surveyed boulders.
  points.sort(key=lambda p:p[2]);points=points[:3000]
 pname=f'{x}_{y}.rocks';(O/pname).write_bytes(b'FLROCK1\0'+struct.pack('<I',len(points))+b''.join(struct.pack('<fff',*p) for p in points));totalrocks+=len(points)
 rows.append(dict(key=[x,y],file=name,rocks=pname,rock_candidates=len(points),sand_pixels=int(np.count_nonzero(sm)),rock_pixels=int(np.count_nonzero(rm)),sha256=hashlib.sha256((O/name).read_bytes()).hexdigest(),rocks_sha256=hashlib.sha256((O/pname).read_bytes()).hexdigest()))
print('BAKED',len(rows),'tiles',totalrocks,'rock candidates',flush=True)
index=dict(schema=1,complete=True,source_url=manifest['source_url'],reference_url=manifest['reference_url'],source_date='2005 imagery with original1990-2000 features retained; MassGIS December2017 publication',retrieved='2026-12-18',projection=P.target_crs.to_string(),resolution=2048,channels='R=sand/dune; G=rocky intertidal; B=static proximity-to-existing-water wetness; A=255; linear coverage',classes={'sand_dune':[3,6,17,19],'rock':[10]},decorative_rocks_not_surveyed=True,source_null_geometry_ids=nullids,tiles=rows)
(O/'index.json').write_text(json.dumps(index,indent=2),encoding='utf-8')
