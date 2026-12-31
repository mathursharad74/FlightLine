"""Include principal regional centers below the population cutoffs; preserve cached urban identities."""
from pathlib import Path
import json,zipfile,math
from shapely.geometry import box,mapping,shape
from shapely.ops import unary_union
R=Path(__file__).resolve().parents[1];S=R/'SourceAssets/RegionalCities';p=S/'city-inventory.json';inv=json.loads(p.read_text(encoding='utf-8'));existing={c['geoname_id'] for c in inv['cities']};extra={'MA':['North Adams','Hyannis','Falmouth','Nantucket'],'NY':['Binghamton','Poughkeepsie','Kingston','Saratoga Springs','Elmira','Watertown','Jamestown','Auburn','Newburgh','Corning','Glens Falls','Oswego','Ogdensburg','Olean','Oneonta'],'NH':['Berlin','Lebanon','Claremont','Littleton','Franklin'],'CT':['New London'],'RI':['Westerly'],'QC':['Baie-Comeau','Gaspe','Matane','Riviere-du-Loup','Roberval','Dolbeau-Mistassini','La Tuque','Mont-Laurier','Mont-Tremblant','Lachute','Cowansville','Amos','Chibougamau']};added=[]
with zipfile.ZipFile(S/'cities5000.zip') as z:
 for line in z.read('cities5000.txt').decode('utf-8').splitlines():
  a=line.split('\t');state=a[10] if a[8]=='US' else 'QC' if a[8]=='CA' and a[10]=='10' else None
  if state not in extra or a[2] not in extra[state] or int(a[0]) in existing or a[6]!='P' or a[7] not in ['PPL','PPLA','PPLA2','PPLA3','PPLA4','PPLC']:continue
  c={'geoname_id':int(a[0]),'name':a[1],'ascii':a[2],'jurisdiction':state,'lat':float(a[4]),'lon':float(a[5]),'population_source_estimate':int(a[14]),'radius_km':4,'modified':a[18],'selection':'principal regional center below population threshold'};added.append(c);inv['cities'].append(c);existing.add(c['geoname_id'])
q=S/'urban-acquisition-plan.json';plan=json.loads(q.read_text(encoding='utf-8'));regions=plan['regions'];old_union=unary_union([shape(r['query_union']) for r in regions]);extra_index=0
for c in added:
 dy=c['radius_km']/111.1;dx=dy/math.cos(math.radians(c['lat']));g=box(c['lon']-dx,c['lat']-dy,c['lon']+dx,c['lat']+dy)
 # Independent small envelopes preserve all existing cache keys; IDs deduplicate at bake time.
 regions.append({'key':f'urban-extra-{extra_index:03d}','bbox':list(g.bounds),'city_ids':[c['geoname_id']],'names':[c['name']],'query_union':mapping(g)});extra_index+=1
inv['principal_regional_centers_added']=[c['ascii'] for c in added];p.write_text(json.dumps(inv,indent=2,ensure_ascii=False),encoding='utf-8');plan.update(city_centers=len(inv['cities']),urban_clusters=len(regions),regions=regions,stable_cache_keys=True);q.write_text(json.dumps(plan,indent=2,ensure_ascii=False),encoding='utf-8');print('PRINCIPAL_CENTERS_ADDED',len(added));print('TOTAL_CITY_CENTERS',len(inv['cities']))
