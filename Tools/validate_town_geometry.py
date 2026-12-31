"""Audit complete queried town footprint coverage, native tiles and settlement anchors."""
from pathlib import Path
import sys,json,hashlib,struct,math,collections
r=Path(__file__).resolve().parents[1];sys.path.insert(0,str(r/'FdmRuntime'));import geography
s=r/'SourceAssets/RegionalCities';o=r/'SceneryRuntime/RegionalCities';t=r/'SourceAssets/RegionalTowns';out=r/'Saved/Validation/AllTowns-20261215';out.mkdir(parents=True,exist_ok=True)
d=json.loads((o/'index.json').read_text(encoding='utf-8'));inv=json.loads((s/'city-inventory.json').read_text(encoding='utf-8'));assert len(d['cities'])==len(inv['cities'])==16095;assert d['town_expansion']['additional_envelopes']==132
acq=json.loads((s/'acquisition-report.json').read_text(encoding='utf-8'));assert acq['complete'] and len(acq['files'])==756;assert json.loads((t/'plan-report.json').read_text(encoding='utf-8'))['administrative_uncovered_square_degrees']==0
exceptions=json.loads((t/'coverage-exceptions.json').read_text(encoding='utf-8'));assert d['counts'].get('no_ground_omitted',0)==len(exceptions['unresolved_offshore_structures'])==2;assert d['counts'].get('failed_triangulation',0)==d['counts'].get('roof_area_failures',0)==0
head=struct.Struct('<Q11f4BIII');total=0;tilecounts={};shape=collections.Counter()
for row in d['tiles']:
 p=o/row['file'];raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==row['sha256'];assert raw[:8]==b'FLCITY2\0';n=struct.unpack_from('<I',raw,8)[0];assert n==row['buildings'];pos=12
 for _ in range(n):
  h=head.unpack_from(raw,pos);pos+=head.size;f=h[1:12];np,nr,ni=h[-3:];assert all(math.isfinite(v) for v in f);assert 0<=f[0]<2001 and 0<=f[1]<2001 and -100<=f[2]<=3000 and 1<=f[3]<=650 and 0<=f[4]<f[3] and f[5]>=12;assert h[12]<=2 and np<=50000 and nr<=10000 and ni<=300000 and ni%3==0;pos+=np*8+nr*4+ni*4;assert pos<=len(raw);shape['rectangles' if h[13]&1 else 'polygon_parts']+=1;shape['bounded_ground_estimate_records']+=bool(h[13]&32)
 assert pos==len(raw);total+=n;tilecounts[tuple(row['key'])]=n
assert total==d['counts']['baked_parts']==sum(d['height_sources'].values());assert shape['bounded_ground_estimate_records']==d['counts'].get('bounded_measured_neighbor_ground',0);anchors=[];no_nearby=[]
for c in d['cities']:
 e,n=geography.project(c['lat'],c['lon']);assert math.hypot(e-c['east_m'],n-c['north_m'])<.02;k=(math.floor(e/2000),math.floor(n/2000));near=sum(tilecounts.get((k[0]+i,k[1]+j),0) for i in range(-2,3) for j in range(-2,3));a={'id':c['geoname_id'],'name':c['ascii'],'jurisdiction':c['jurisdiction'],'mapped_parts_in_surrounding_10km_square':near};anchors.append(a)
 if not near:no_nearby.append(a)

report={'passed':True,'native_index_sha256':hashlib.sha256((o/'index.json').read_bytes()).hexdigest(),'building_parts':total,'native_tiles':len(d['tiles']),'shape_counts':dict(shape),'anchors':anchors,'no_nearby':no_nearby}
(out/'geometry-audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print('Native town geometry and settlement anchors passed:',total,len(d['tiles']))
