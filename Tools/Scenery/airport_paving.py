"""Add source-derived airfield paving to affected terrain atlases; leave elevations unchanged."""
from common import *
import math,collections,re
a,cfg=arguments();w=a.workspace;sys.path.insert(0,str(PROJECT/'Tools/CityPython'))
import shapely,numpy as np,pyarrow.parquet as pq
from shapely.geometry import shape,LineString,box,mapping
from shapely.strtree import STRtree
from shapely.ops import unary_union
from pyproj import CRS,Transformer
from PIL import Image
from rasterio.features import rasterize
from rasterio.transform import from_origin
out=w/'SceneryRuntime/RegionalCities/Ground';index=read(out/'visuals-index.json');air=read(w/'SceneryRuntime/Airports/index.json')
projection=CRS.from_proj4('+proj=aeqd +lat_0=42.35105816666667 +lon_0=-71.01179388888889 +y_0=-800 +ellps=WGS84 +units=m');inverse=Transformer.from_crs(projection,4326,always_xy=True)
geometries=[];colors=[];ids=[];seen=set();estimated_widths=0
legal=unary_union([shape(f['geometry']) for f in read(w/'SourceAssets/RegionalCities/scenery-regions.geojson')['features']]);shapely.prepare(legal)
def add(g,color,identifier):
 if g is None or g.is_empty or g.geom_type not in ('Polygon','MultiPolygon'):return
 if not g.is_valid:g=shapely.make_valid(g)
 if not legal.intersects(g):return
 if not legal.covers(g):g=g.intersection(legal)
 if g.is_empty or g.area<1e-12:return
 geometries.append(g);colors.append(color);ids.append(identifier)
for meta in air['infrastructure_sources']:
 source=pq.ParquetFile(w/'SourceAssets/AirportInfrastructure'/meta['file']);columns=[name for name in ('id','geometry','class','surface','source_tags') if name in source.schema_arrow.names]
 for row in source.read(columns=columns).to_pylist():
  if row['id'] in seen:continue
  seen.add(row['id'])
  if row['class'] not in ('apron','taxiway'):continue
  tags=dict(row.get('source_tags') or {});surface=str(row.get('surface') or tags.get('surface') or '').upper()
  if any(x in surface for x in ('UNPAVED','UNSEALED','GRASS','GRAVEL','GRVL','TURF','DIRT','WATER','EARTH','SAND')):continue
  g=shapely.from_wkb(row['geometry'])
  if g.geom_type in ('LineString','MultiLineString'):
   # A schematic width is disclosed when mapped centerlines lack a width.
   try:
    text=str(tags.get('width',''));m=re.match(r'^\s*(\d+(?:\.\d+)?)',text);assert m
    width=float(m[1])*(.3048 if 'ft' in text or "'" in text else 1);assert 2<=width<=80
   except (ValueError,IndexError,AssertionError):width=18.;estimated_widths+=1
   forward=Transformer.from_crs(4326,projection,always_xy=True);g=shapely.transform(g,forward.transform,interleaved=False).buffer(width/2,cap_style=2);g=shapely.transform(g,inverse.transform,interleaved=False)
  add(g,(67,68,70) if row['class']=='apron' else (43,44,47),row['id'])
for airport in air['airports']:
 if airport['type']=='heliport':continue
 for runway in airport['runways']:
  surface=runway['surface'].upper();width=runway['width_m']
  if width is None or width<=0 or not (surface=='PAVED' or any(x in surface for x in ('ASP','CON','BIT'))):continue
  g=LineString([runway['a'],runway['b']]).buffer(width/2,cap_style=2);add(shapely.transform(g,inverse.transform,interleaved=False),(25,26,29),airport['ident']+'/'+str(runway['id']))
tree=STRtree(geometries);changed=[];rows=[]
for record in index['tiles']:
 x,y=record['key'];tile=box(x/8,y/8,(x+1)/8,(y+1)/8);hits=list(tree.query(tile))
 if not hits:continue
 p=out/record['image'];image=np.asarray(Image.open(p).convert('RGBA')).copy();n=image.shape[0];transform=from_origin(x/8,(y+1)/8,.125/n,.125/n)
 selected=[int(i) for i in hits if geometries[int(i)].intersects(tile)]
 if not selected:continue
 # Aprons first, taxiways next, dark runway strips last.
 selected.sort(key=lambda i:sum(colors[i]),reverse=True)
 layer=rasterize([(mapping(geometries[i].intersection(tile)),i+1) for i in selected],out_shape=(n,n),transform=transform,fill=0,dtype='int32',all_touched=True)
 for i in selected:
  pixels=layer==i+1;image[pixels,:3]=colors[i];image[pixels,3]=255
 before=record['image_sha256'];tmp=p.with_suffix('.aviation.png');Image.fromarray(image).save(tmp);after=sha(tmp)
 if before!=after:tmp.replace(p);changed.append(p.relative_to(w/'SceneryRuntime').as_posix())
 else:tmp.unlink()
 record['image_sha256']=after;record['aviation_paving']=True
 rows.append({'key':[x,y],'features':[ids[i] for i in selected]})
index['aviation_paving']={'source':'Attributed pinned Overture apron/taxiway geometry plus known-width published/mapped paved runways','release':cfg['overture_release'],'license':'Overture-derived ODbL1.0, OurAirports public domain','schematic_taxiway_width_m':18,'centerlines_with_estimated_width':estimated_widths,'surface_policy':'Known grass/dirt/gravel/water excluded. Unknown apron/taxiway surface uses a neutral schematic paving palette; not a surveyed surface/material guarantee. No elevations or shoreline masks changed.'}
write(out/'visuals-index.json',index);write(w/'airport-paving-provenance.json',{'features':len(geometries),'tiles':rows,'changed_images':changed,**index['aviation_paving']});result(w,'airport_paving',changed_images=len(changed),affected_tiles=len(rows),features=len(geometries),index_sha256=sha(out/'visuals-index.json'));print('AIRPORT_PAVING_COMPLETE',len(rows),'tiles',len(changed),'changed',flush=True)
