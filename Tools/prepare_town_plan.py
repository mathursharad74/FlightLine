"""Remove city population cutoffs and plan full administrative footprint coverage."""
from pathlib import Path
import sys,json,zipfile,math,shutil,collections
r=Path(__file__).resolve().parents[1];sys.path.insert(0,str(r/'Tools/CityPython'))
import shapely,pyarrow.parquet as pq
from shapely.geometry import shape,box,mapping,Point
from shapely.ops import unary_union
s=r/'SourceAssets/RegionalCities';t=r/'SourceAssets/RegionalTowns';backup=t/'major-city-baseline';backup.mkdir(exist_ok=True)
for name in ['city-inventory.json','urban-acquisition-plan.json','acquisition-report.json','roads-acquisition-report.json']:
 if not (backup/name).exists():shutil.copy2(s/name,backup/name)
inv=json.loads((backup/'city-inventory.json').read_text(encoding='utf-8'));plan=json.loads((backup/'urban-acquisition-plan.json').read_text(encoding='utf-8'));old={c['geoname_id'] for c in inv['cities']}
polys={f['properties']['STUSAB']:shape(f['geometry']) for f in json.loads((s/'six-state-boundaries.geojson').read_text(encoding='utf-8'))['features']};polys['QC']=unary_union([shapely.from_wkb(x['geometry']) for x in pq.read_table(s/'canada-provinces.parquet',columns=['region','geometry']).to_pylist() if x['region']=='CA-QC'])
added=[]
for cc in ['US','CA']:
 with zipfile.ZipFile(t/(cc+'.zip')) as z:
  for raw in z.open(cc+'.txt'):
   a=raw.decode('utf-8').rstrip('\n').split('\t');jur=a[10] if cc=='US' else 'QC' if a[10]=='10' else None
   if jur not in polys or a[6]!='P' or a[7] in ['PPLH','PPLQ','PPLW'] or int(a[0]) in old:continue
   lat,lon=float(a[4]),float(a[5])
   if not polys[jur].covers(Point(lon,lat)):continue
   c={'geoname_id':int(a[0]),'name':a[1],'ascii':a[2],'jurisdiction':jur,'lat':lat,'lon':lon,'population_source_estimate':int(a[14] or 0),'radius_km':2,'modified':a[18],'selection':'named settlement without population cutoff','feature_code':a[7]};added.append(c);old.add(c['geoname_id'])
inv['cities']+=added;inv['scope']='All current named populated settlements in GeoNames within requested jurisdictions; includes neighborhoods and hamlets, not an authoritative municipal register'
regions=plan['regions'];legal=unary_union(list(polys.values()));prior=unary_union([shape(x['query_union']) for x in regions]);usa=unary_union([v for k,v in polys.items() if k!='QC']);new=[]
for group,g,step in [('us',usa,1),('qc',polys['QC'],2)]:
 x0,y0,x1,y1=g.bounds
 for x in range(math.floor(x0/step)*step,math.ceil(x1),step):
  for y in range(math.floor(y0/step)*step,math.ceil(y1),step):
   geom=box(x,y,x+step,y+step).intersection(g).difference(prior)
   if geom.is_empty or geom.area<1e-9:continue
   codes=[k for k,v in polys.items() if v.intersects(geom)];ids=[c['geoname_id'] for c in inv['cities'] if geom.covers(Point(c['lon'],c['lat']))]
   new.append({'key':f'towns-{group}-{x}_{y}','bbox':list(geom.bounds),'city_ids':ids,'jurisdictions':codes,'names':[],'query_union':mapping(geom)})
regions+=new;plan.update(regions=regions,urban_clusters=len(regions),city_centers=len(inv['cities']),stable_cache_keys=True,full_administrative_footprint_coverage=True)
for name,obj in [('city-inventory.json',inv),('urban-acquisition-plan.json',plan)]: (s/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf-8')
coverage=unary_union([shape(x['query_union']) for x in regions]);missing=legal.difference(coverage).area
assert missing<1e-8,missing
out={'catalogue_entries':len(inv['cities']),'added':len(added),'by_jurisdiction':dict(collections.Counter(c['jurisdiction'] for c in inv['cities'])),'new_acquisition_envelopes':len(new),'administrative_uncovered_square_degrees':missing,'selection':inv['scope']};(t/'plan-report.json').write_text(json.dumps(out,indent=2),encoding='utf-8');print(json.dumps(out),flush=True)
