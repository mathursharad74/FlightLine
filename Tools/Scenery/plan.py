from common import *
import urllib.request,urllib.parse,math,zipfile,collections
a,cfg=arguments();w=a.workspace;sys.path.insert(0,str(PROJECT/'Tools/CityPython'))
import shapely,pyarrow.parquet as pq
from shapely.geometry import shape,box,mapping,Point
from shapely.ops import unary_union
s=w/'SourceAssets/RegionalCities';t=w/'SourceAssets/RegionalTowns'
features=read(s/'six-state-boundaries.geojson')['features'];existing={f['properties']['STUSAB'] for f in features}
required_us={x.split('-')[1] for x in cfg['regions'] if x.startswith('US-')}
if required_us-existing:
 query={'where':"STUSAB IN ("+','.join("'"+x+"'" for x in sorted(required_us-existing))+')','outFields':'STATE,STUSAB,NAME,AREALAND,AREAWATER','outSR':4326,'returnGeometry':'true','f':'geojson','maxAllowableOffset':.00005}
 url='https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/State_County/MapServer/0/query?'+urllib.parse.urlencode(query)
 with urllib.request.urlopen(url,timeout=120) as src:new=json.load(src)
 assert {f['properties']['STUSAB'] for f in new['features']}==required_us-existing
 features+=new['features'];write(s/'additional-us-boundary-source.json',{'url':url,'source':'US Census TIGERweb, public domain','features':new['features']})
write(s/'six-state-boundaries.geojson',{'type':'FeatureCollection','features':features})
polys={f['properties']['STUSAB']:shape(f['geometry']) for f in features if f['properties']['STUSAB'] in required_us}
required_ca={x for x in cfg['regions'] if x.startswith('CA-')}
province_rows=pq.read_table(s/'canada-provinces.parquet',columns=['region','geometry']).to_pylist()
for code in sorted(required_ca):
 gs=[shapely.from_wkb(x['geometry']) for x in province_rows if x['region']==code];assert gs,('Missing province boundary',code);polys[code.split('-')[1]]=unary_union(gs)
write(s/'scenery-regions.geojson',{'type':'FeatureCollection','features':[{'type':'Feature','properties':{'code':k},'geometry':mapping(v)} for k,v in polys.items()]})
inv=read(w/'SourceAssets/PipelineBaseline/city-inventory.json');plan=read(w/'SourceAssets/PipelineBaseline/urban-acquisition-plan.json');seen={c['geoname_id'] for c in inv['cities']};added=[]
ca_admin={'08':'ON','10':'QC'}
for cc in ('US','CA'):
 with zipfile.ZipFile(t/(cc+'.zip')) as z:
  for raw in z.open(cc+'.txt'):
   f=raw.decode('utf-8').rstrip('\n').split('\t');code=f[10] if cc=='US' else ca_admin.get(f[10]);gid=int(f[0])
   if code not in polys or f[6]!='P' or f[7] in ('PPLH','PPLQ','PPLW') or gid in seen:continue
   lat,lon=float(f[4]),float(f[5])
   if not polys[code].covers(Point(lon,lat)):continue
   added.append(dict(geoname_id=gid,name=f[1],ascii=f[2],jurisdiction=code,lat=lat,lon=lon,population_source_estimate=int(f[14] or 0),radius_km=2,modified=f[18],selection='Named settlement without population cutoff',feature_code=f[7]));seen.add(gid)
inv['cities']+=added;inv['scope']='Named settlements in requested polygons; neighborhoods/hamlets included, not municipality-register completeness'
baseline_codes={c['jurisdiction'] for c in inv['cities'] if c['geoname_id'] not in {x['geoname_id'] for x in added}}
baseline_legal=unary_union([polys[k] for k in baseline_codes])
# Old city download rectangles can extend outside the formerly baked legal area.
# They are not evidence that the newly requested side of a border was generated.
prior=unary_union([shape(x['query_union']) for x in plan['regions']]).intersection(baseline_legal);new_regions=[]
for iso in cfg['add_regions']:
 code=iso.split('-')[1];g=polys[code];step=2 if iso.startswith('CA-') else 1;x0,y0,x1,y1=g.bounds;group='ca' if iso.startswith('CA-') else 'us'
 for x in range(math.floor(x0/step)*step,math.ceil(x1),step):
  for y in range(math.floor(y0/step)*step,math.ceil(y1),step):
   part=g.intersection(box(x,y,x+step,y+step)).difference(prior)
   if part.is_empty or part.area<1e-9:continue
   new_regions.append(dict(key=f'towns-{group}-{code.lower()}-{x}_{y}',bbox=list(part.bounds),city_ids=[c['geoname_id'] for c in inv['cities'] if part.covers(Point(c['lon'],c['lat']))],names=[],jurisdictions=[code],query_union=mapping(part)))
plan['regions']+=new_regions;plan.update(stable_cache_keys=True,full_administrative_footprint_coverage=True,city_centers=len(inv['cities']),urban_clusters=len(plan['regions']))
legal=unary_union(list(polys.values()));coverage=unary_union([shape(x['query_union']) for x in plan['regions']]);assert legal.difference(coverage).area<1e-8
write(s/'city-inventory.json',inv);write(s/'urban-acquisition-plan.json',plan);write(w/'expansion-keys.json',[x['key'] for x in new_regions]);write(w/'scenery-profile.json',cfg)
result(w,'plan',settlement_entries=len(inv['cities']),added_settlements=len(added),by_region=dict(collections.Counter(c['jurisdiction'] for c in inv['cities'])),new_envelopes=len(new_regions),keys_file='expansion-keys.json',uncovered_square_degrees=legal.difference(coverage).area,plan_sha256=sha(s/'urban-acquisition-plan.json'),catalogue_sha256=sha(s/'city-inventory.json'),regions_sha256=sha(s/'scenery-regions.geojson'))
print(json.dumps(read(w/'results/plan.json')),flush=True)
