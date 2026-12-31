"""Audit every generated runtime artifact and retain a package-verifiable manifest."""
from common import *
import csv,collections,math,concurrent.futures as cf
sys.path.insert(0,str(PROJECT/'Tools/CityPython'))
import numpy as np
import shapely
from shapely.geometry import shape,box
a,cfg=arguments();w=a.workspace;r=w/'SceneryRuntime';city=read(r/'RegionalCities/index.json');ground=read(r/'RegionalCities/Ground/index.json');air=read(r/'Airports/index.json')
assert len(city['cities'])==len(read(w/'SourceAssets/RegionalCities/city-inventory.json')['cities'])
assert city['counts']['baked_parts']==sum(x['buildings'] for x in city['tiles'])
assert city['counts']['baked_parts']>=15394724
assert set(air['regions'])==set(cfg['regions']) and not air.get('unresolved_elevations')
expected=set()
with (w/'SourceAssets/Airports/airports.csv').open(encoding='utf-8-sig',newline='') as f:
 for q in csv.DictReader(f):
  if q['iso_region'] not in cfg['regions'] or q['type'] in ('closed','closed_airport'):continue
  if q['type']=='heliport' and not cfg['airports']['include_heliports']:continue
  if q['type']=='seaplane_base' and not cfg['airports']['include_seaplane_bases']:continue
  expected.add(q['ident'])
assert {x['ident'] for x in air['airports']}==expected,'Airport source coverage mismatch'
assert all(x['type'] not in ('closed','closed_airport') and (x['published_elevation_m'] is not None or x.get('terrain_elevation_m') is not None) for x in air['airports'])
assert ground['full_profile_regions'] is True and set(ground['regions'])==set(cfg['regions'])
checks=[];expected_hashes={};runtime_root=r.resolve()
def check(root,row,field,hashfield):
 if field not in row:return
 relative=Path(row[field]);assert not relative.is_absolute() and '..' not in relative.parts
 p=root/relative;key=p.relative_to(r).as_posix()
 assert key not in expected_hashes or expected_hashes[key]==row.get(hashfield),key
 expected_hashes[key]=row.get(hashfield)
for row in city['tiles']:check(r/'RegionalCities',row,'file','sha256')
core_rows={tuple(x['key']):x for x in read(r/'Northeast/index.json')['tiles']};preserved=0
required=read(w/'SourceAssets/RegionalTowns/ground-plan.json')['required_tiles']
required_keys=set()
for feature in read(w/'SourceAssets/RegionalCities/scenery-regions.geojson')['features']:
 g=shape(feature['geometry']);shapely.prepare(g);x0,y0,x1,y1=g.bounds
 for x in range(math.floor(x0*8),math.ceil(x1*8)):
  for y in range(math.floor(y0*8),math.ceil(y1*8)):
   tile=box(x/8,y/8,(x+1)/8,(y+1)/8)
   if g.contains(tile) or (g.intersects(tile) and g.intersection(tile).area>1e-10):required_keys.add((x,y))
actual_keys=set(core_rows)|{tuple(x['key']) for x in ground['tiles']}
assert len(required_keys)==required and required_keys<=actual_keys,'Terrain key coverage differs from full-region plan'
visual_rows=read(r/'RegionalCities/Ground/visuals-index.json')['tiles']
assert required_keys<={tuple(x['key']) for x in visual_rows},'Cartographic coverage gap'
for row in ground['tiles']:
 for field,h in [('file','sha256'),('landmask_file','landmask_sha256'),('datum_mask_file','datum_mask_sha256')]:check(r/'RegionalCities/Ground',row,field,h)
 if row.get('replace_core'):
  old=np.fromfile(r/'Northeast'/core_rows[tuple(row['key'])]['file'],dtype='<f4');new=np.fromfile(r/'RegionalCities/Ground'/row['file'],dtype='<f4');valid=np.isfinite(old);assert np.array_equal(old[valid],new[valid]),'Accepted core height changed';preserved+=int(valid.sum())
for row in visual_rows:
 for field,h in [('image','image_sha256'),('shore','shore_sha256')]:check(r/'RegionalCities/Ground',row,field,h)
def verify_file(p):
 p.resolve().relative_to(runtime_root);key=p.relative_to(r).as_posix();digest=sha(p)
 if expected_hashes.get(key) is not None:assert digest==expected_hashes[key],key
 return {'file':key,'bytes':p.stat().st_size,'sha256':digest}
files=iter(p for folder in ('RegionalCities','Airports') for p in sorted((r/folder).rglob('*')) if p.is_file());seen=set()
with cf.ThreadPoolExecutor(max_workers=4) as pool:
 pending=collections.deque()
 for _ in range(32):
  p=next(files,None)
  if p is not None:pending.append(pool.submit(verify_file,p))
 while pending:
  row=pending.popleft().result();checks.append(row);seen.add(row['file'])
  if len(checks)%10000==0:write(w/'audit-progress.json',{'verified_files':len(checks)});print('AUDIT_FILES',len(checks),flush=True)
  p=next(files,None)
  if p is not None:pending.append(pool.submit(verify_file,p))
assert set(expected_hashes)<=seen,'Referenced runtime files missing from package manifest'
manifest=w/'runtime-manifest.json';write(manifest,{'schema':1,'files':checks,'preserved_finite_core_overlay_samples':preserved})
result(w,'audit',passed=True,settlements=len(city['cities']),building_parts=city['counts']['baked_parts'],airports=len(expected),runways=air['runway_count'],ground_tiles=len(ground['tiles']),runtime_files=len(checks),runtime_bytes=sum(q['bytes'] for q in checks),manifest_sha256=sha(manifest),limits=['Mapped source omissions remain; no authoritative all-real-world-property guarantee','NAVD88/CGVD28 datums explicit, not harmonized','20-mile locators are optional simulation assistance; physical lights follow source lighted status','No physical headset acceptance in data audit'])
