"""Documented coastline classification, kept separate from measured DEM samples."""
from pathlib import Path
import json,zipfile,urllib.request,hashlib
import numpy as np,shapefile
from shapely.geometry import shape,mapping,Polygon,box
from shapely.ops import unary_union
from rasterio.features import rasterize
from rasterio.transform import from_origin
R=Path(__file__).resolve().parents[1];P=R/'SourceAssets/Northeast';O=R/'SceneryRuntime/Northeast'
p=P/'cb_2025_us_state_500k.zip'
if not p.exists():urllib.request.urlretrieve('https://www2.census.gov/geo/tiger/GENZ2025/shp/cb_2025_us_state_500k.zip',p)
z=zipfile.ZipFile(p);stem=next(n[:-4] for n in z.namelist() if n.endswith('.shp'));reader=shapefile.Reader(shp=z.open(stem+'.shp'),shx=z.open(stem+'.shx'),dbf=z.open(stem+'.dbf'));polys=[]
for rec in reader.iterShapeRecords():
 g=shape(rec.shape.__geo_interface__)
 if g.bounds[2]<-81 or g.bounds[0]>-68 or g.bounds[3]<39 or g.bounds[1]>46:continue
 polys.append(g)
land=unary_union(polys);legal=json.loads((P/'census-2026-states.geojson').read_text());targets={f['properties']['STUSAB']:shape(f['geometry']) for f in legal['features']}
missing=[(-72,40),(-70,42)];report={'source':'Census2025 1:500000 cartographic state boundaries; coastline generalization retained, not exact shoreline survey','url':'https://www2.census.gov/geo/tiger/GENZ2025/shp/cb_2025_us_state_500k.zip','sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'missing_source_land_intersections_deg2':{str(k):land.intersection(box(k[0],k[1],k[0]+1,k[1]+1)).area for k in missing}}
# Preserve finer existing official MA municipal shoreline classification in MA scope.
municipal=json.loads((R/'SceneryRuntime/Massachusetts/vectors/municipal-land-mask.json').read_text());ma=[]
for town in municipal['municipalities']:
 rings=town['rings'];geom=None
 for ring in rings:
  if len(ring)<3:continue
  g=Polygon([(p[0]/82300-71.01179388888889,(p[1]+800)/111320+42.35105816666667) for p in ring]);g=g if g.is_valid else g.buffer(0);geom=g if geom is None else geom.symmetric_difference(g)
 if geom is not None:ma.append(geom)
mageom=unary_union(ma);land=land.difference(targets['MA']).union(mageom)
manifest=json.loads((O/'index.json').read_text());dest=O/'landmask';dest.mkdir(exist_ok=True)
for row in manifest['tiles']:
 x,y=row['key'];b=box(*row['bounds_deg']);g=land.intersection(b.buffer(1/3600));mask=rasterize([(mapping(g),1)] if not g.is_empty else [],out_shape=(451,451),transform=from_origin(x/8-1/7200,(y+1)/8+1/7200,1/3600,1/3600),fill=0,dtype='uint8') if not g.is_empty else np.zeros((451,451),dtype=np.uint8)
 mask=np.flipud(mask).copy();(dest/f'{x}_{y}.u8').write_bytes(mask.tobytes());row['landmask_file']=f'landmask/{x}_{y}.u8';row['landmask_sha256']=hashlib.sha256(mask.tobytes()).hexdigest()
 if not row['valid_samples'] and mask.any():report.setdefault('missing_land_tiles',[]).append(row['key'])
manifest['coastline_source']=report['source']+'; finer existing MassGIS municipal rings in MA';manifest['missing_source_cells_verified_no_cartographic_land']=all(v<1e-10 for v in report['missing_source_land_intersections_deg2'].values());manifest['full_land_coverage_verified']=not report.get('missing_land_tiles');manifest['coverage_limit']='Full land tiles at recorded generalized shoreline resolution; fractional nodata/cell gaps separately audited, not proof that every1m island is modeled';(O/'index.json').write_text(json.dumps(manifest,indent=2));(P/'coastline-validation.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)
