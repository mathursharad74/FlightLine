"""Audit the shipped city database, coverage anchors, projection and source height records."""
from pathlib import Path
import json,hashlib,struct,math,collections,sys
R=Path(__file__).resolve().parents[1];O=R/'SceneryRuntime/RegionalCities';sys.path.insert(0,str(R/'FdmRuntime'));import geography
D=json.loads((O/'index.json').read_text(encoding='utf-8'));assert len(D['cities'])==257;assert set(c['jurisdiction'] for c in D['cities'])=={'MA','NY','VT','CT','RI','NH','QC'};assert sum(D['height_sources'].values())==D['counts']['baked_parts'];assert D['counts'].get('no_ground_omitted',0)==0 and D['counts'].get('failed_triangulation',0)==0 and D['counts'].get('roof_area_failures',0)==0
HEAD=struct.Struct('<Q11f4BIII');assert HEAD.size==68;total=0;counts=collections.Counter();tile_counts={}
for row in D['tiles']:
 p=O/row['file'];raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==row['sha256'];assert raw[:8]==b'FLCITY2\0';n=struct.unpack_from('<I',raw,8)[0];assert n==row['buildings'];pos=12
 for _ in range(n):
  h=HEAD.unpack_from(raw,pos);pos+=HEAD.size;f=h[1:12];mat,flags=h[12:14];np,nr,ni=h[-3:];assert all(math.isfinite(x) for x in f);assert 0<=f[0]<2001 and 0<=f[1]<2001 and -100<=f[2]<=3000 and 1<=f[3]<=650 and 0<=f[4]<f[3] and f[5]>=12;assert mat<=2 and np<=50000 and nr<=10000 and ni<=300000 and ni%3==0
  pos+=np*8+nr*4+ni*4;assert pos<=len(raw);counts['records']+=1;counts['source_height' if flags&2 else 'estimated_height']+=1;counts['rectangular_instances' if flags&1 else 'polygon_parts']+=1
 assert pos==len(raw);total+=n;tile_counts[tuple(row['key'])]=n
assert total==D['counts']['baked_parts'];anchors=[]
for c in D['cities']:
 e,n=geography.project(c['lat'],c['lon']);assert math.hypot(e-c['east_m'],n-c['north_m'])<.02,(c['name'],'projection');k=(math.floor(e/2000),math.floor(n/2000));near=sum(tile_counts.get((k[0]+i,k[1]+j),0) for i in range(-2,3) for j in range(-2,3));assert near>=50,(c['name'],near);anchors.append({'id':c['geoname_id'],'name':c['name'],'jurisdiction':c['jurisdiction'],'nearby_mapped_parts':near})
g=json.loads((O/'Ground/index.json').read_text(encoding='utf-8'));datums=collections.Counter()
for row in g['tiles']:
 assert row['vertical_datum'] in ['NAVD88','CGVD28'];datums[row['vertical_datum']]+=1
 for key,field in [('file','sha256'),('landmask_file','landmask_sha256')]:assert hashlib.sha256((O/'Ground'/row[key]).read_bytes()).hexdigest()==row[field],row['key']
v=json.loads((O/'Ground/visuals-index.json').read_text(encoding='utf-8'))
for row in v['tiles']:
 for key,field in [('image','image_sha256'),('shore','shore_sha256')]:assert hashlib.sha256((O/'Ground'/row[key]).read_bytes()).hexdigest()==row[field]
prov=json.loads((O/'provenance-index.json').read_text(encoding='utf-8'));assert hashlib.sha256((O/prov['file']).read_bytes()).hexdigest()==prov['compressed_sha256']
report={'passed':True,'city_centers':257,'jurisdiction_counts':dict(collections.Counter(c['jurisdiction'] for c in D['cities'])),'native_city_tiles':len(D['tiles']),'building_parts':total,'height_and_shape_counts':dict(counts),'courtyard_rings':D['counts']['courtyard_rings'],'source_ground_gaps_at_buildings':0,'city_support_ground_tiles':len(g['tiles']),'ground_datums':dict(datums),'cartographic_ground_tiles':len(v['tiles']),'city_projection_and_population_anchors':anchors,'limits':'Catalog/geometry/source checks; no claim of every municipality/facade or independent survey accuracy of source-provided ML heights. Quebec city support is not full province terrain.'};out=R/'Saved/Validation/MajorCities-20261215';out.mkdir(parents=True,exist_ok=True);(out/'data-audit.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8');print(json.dumps({k:v for k,v in report.items() if k!='city_projection_and_population_anchors'},indent=2))
