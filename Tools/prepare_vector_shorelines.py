"""Fine visual shoreline coverage; source DEM data remains untouched."""
from pathlib import Path
import json,zipfile,hashlib,math
import numpy as np,shapefile
from shapely.geometry import shape,Polygon,box,mapping
from shapely.ops import unary_union
from rasterio.features import rasterize
from rasterio.transform import from_origin
from PIL import Image
from shore_distance_coverage import distance_coverage
R=Path(__file__).resolve().parents[1];root=R/'SceneryRuntime/Northeast';assets=R/'SourceAssets/Northeast';out=root/'shoreline';out.mkdir(exist_ok=True)
p=assets/'cb_2025_us_state_500k.zip';z=zipfile.ZipFile(p);stem=next(n[:-4] for n in z.namelist() if n.endswith('.shp'));reader=shapefile.Reader(shp=z.open(stem+'.shp'),shx=z.open(stem+'.shx'),dbf=z.open(stem+'.dbf'));polys=[]
for rec in reader.iterShapeRecords():
 g=shape(rec.shape.__geo_interface__)
 if g.bounds[2]>=-81 and g.bounds[0]<=-68 and g.bounds[3]>=39 and g.bounds[1]<=46:polys.append(g)
land=unary_union(polys);print('CENSUS_LAND',flush=True)
def geom(rings):
 g=None
 for ring in rings:
  if len(ring)<4:continue
  q=Polygon(ring);q=q if q.is_valid else q.buffer(0);g=q if g is None else g.symmetric_difference(q)
 return g
ma=[]
for p in (R/'SourceAssets/Massachusetts/vectors/raw/mask').glob('*.json'):
 for f in json.loads(p.read_text())['features']:
  if f.get('geometry'):ma.append(geom(f['geometry']['rings']))
ma=unary_union([g for g in ma if g is not None]);legal=json.loads((assets/'census-2026-states.geojson').read_text());target=next(shape(f['geometry']) for f in legal['features'] if f['properties']['STUSAB']=='MA');land=land.difference(target).union(ma);coast=ma.boundary
cache={}
def height(lon,lat):
 k=math.floor(lon*8),math.floor(lat*8);p=root/f'elevation/{k[0]}_{k[1]}.f32'
 if not p.exists():return None
 if k not in cache:
  if len(cache)>8:cache.pop(next(iter(cache)))
  cache[k]=np.fromfile(p,dtype='<f4').reshape(451,451)
 a=cache[k];x=min(450,max(0,round((lon-k[0]/8)*3600)));y=min(450,max(0,round((lat-k[1]/8)*3600)));v=float(a[y,x]);return v if math.isfinite(v) else None
water=[];codes={8:0,6:0}
for p in (R/'SourceAssets/Massachusetts/vectors/raw/water').glob('*.json'):
 for f in json.loads(p.read_text())['features']:
  a=f['attributes'];code=a['POLY_CODE'];geo=f.get('geometry');g=None
  if code not in (6,8) or not geo:continue
  # Keep high freshwater lakes at their measured elevation; only sea-level
  # wide rivers close to the mapped coast join the sea-level coverage layer.
  if code==6:
   ring=geo['rings'][0];xs=[p[0] for p in ring];ys=[p[1] for p in ring];mid=((min(xs)+max(xs))/2,(min(ys)+max(ys))/2)
   if mid[0]<-71.6 or mid[0]>-69.8 or coast.distance(shape({'type':'Point','coordinates':mid}))>.07:continue
   g=geom(geo['rings'])
   if g is None:continue
   inside=g.representative_point();h=height(inside.x,inside.y)
   if h is None or h>2.5:continue
  if g is None:g=geom(geo['rings'])
  if g is not None:water.append(g);codes[code]+=1
print('WATER_FEATURES',codes,flush=True);sea=unary_union(water);land=land.difference(sea);boundary=land.boundary;rows=json.loads((root/'index.json').read_text())['tiles'];manifest=[]
for row in rows:
 x,y=row['key'];tile=box(*row['bounds_deg'])
 if not boundary.intersects(tile):continue
 g=land.intersection(tile.buffer(.0002));mode='sea_clip' if row.get('min_m') is None or row['min_m']<8 else 'lake_color';n=2048 if mode=='sea_clip' else 1024;hi=4096 if mode=='sea_clip' else n
 arr=rasterize([(mapping(g),255)] if not g.is_empty else [],out_shape=(hi,hi),transform=from_origin(x/8,(y+1)/8,.125/hi,.125/hi),fill=0,dtype='uint8')
 image=Image.fromarray(arr);image=image.resize((n,n),Image.Resampling.BOX) if hi!=n else image
 image=Image.fromarray(distance_coverage(g,np.asarray(image),x/8,y/8,n)) if mode=='sea_clip' else image
 path=out/f'{x}_{y}.png';image.save(path)
 manifest.append({'key':[x,y],'file':f'shoreline/{x}_{y}.png','mode':mode,'resolution':n,'coverage':('vector signed-distance:85/255=mapped edge' if mode=='sea_clip' else 'linear land coverage'),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
d={'schema':1,'source':'Census cartographic1:500k vector coastline, replaced in MA with official raw MassGIS municipal shoreline minus MassDEP1:25k bay/ocean and selected measured-low coastal wide rivers','water_codes':codes,'reference':'https://www.mass.gov/info-details/massgis-data-massdep-hydrography-125000','policy':'Visual vector coverage masks; preserves real docks/corners, avoids coarse DEM square edges. Native DEM floats/physical heights unmodified. Cosmetic low-shore apron18cm; inland lakes retain terrain height and use shoreline color coverage. No tidal/survey completeness claim.','tiles':manifest};(root/'shoreline-index.json').write_text(json.dumps(d,indent=2),encoding='utf-8');print('SHORELINE_TILES',len(manifest),flush=True)
