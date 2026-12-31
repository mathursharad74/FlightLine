from common import *
import csv,urllib.request,math,datetime
a,cfg=arguments();w=a.workspace;s=w/'SourceAssets/Airports';s.mkdir(parents=True,exist_ok=True)
for name in ('airports.csv','runways.csv','regions.csv'):
 p=s/name;meta=p.with_suffix('.source.json');url='https://davidmegginson.github.io/ourairports-data/'+name
 if not (p.exists() and meta.exists() and sha(p)==read(meta)['sha256']):
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Flightline-offline-scenery/1.0'}),timeout=120) as src,p.with_suffix('.partial').open('wb') as out:shutil.copyfileobj(src,out)
  p.with_suffix('.partial').replace(p);write(meta,{'url':url,'sha256':sha(p),'license':'Public domain','retrieved_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()})
sys.path.insert(0,str(PROJECT/'FdmRuntime'));import geography
def num(v):
 try:
  q=float(v);return q if math.isfinite(q) else None
 except (TypeError,ValueError):return None
airports={}
for row in csv.DictReader((s/'airports.csv').open(encoding='utf-8-sig')):
 if row['iso_region'] not in cfg['regions']:continue
 if not cfg['airports']['include_closed'] and row['type'] in ('closed','closed_airport'):continue
 if not cfg['airports']['include_heliports'] and row['type']=='heliport':continue
 if not cfg['airports']['include_seaplane_bases'] and row['type']=='seaplane_base':continue
 lat,lon=num(row['latitude_deg']),num(row['longitude_deg'])
 if lat is None or lon is None:raise ValueError(('Airport has no valid location',row['ident']))
 e,n=geography.project(lat,lon);elev=num(row['elevation_ft'])
 airports[row['ident']]={'id':int(row['id']),'ident':row['ident'],'name':row['name'],'type':row['type'],'region':row['iso_region'],'lat':lat,'lon':lon,'east_m':e,'north_m':n,'published_elevation_m':elev*.3048 if elev is not None else None,'elevation_datum':'Published MSL; local geoid/datum not independently harmonized','runways':[],'source':'OurAirports public-domain snapshot','locator':True}
exceptions=[]
for row in csv.DictReader((s/'runways.csv').open(encoding='utf-8-sig')):
 airport=airports.get(row['airport_ident'])
 if not airport or row['closed']=='1':continue
 ends=[num(row.get(x)) for x in ('le_latitude_deg','le_longitude_deg','he_latitude_deg','he_longitude_deg')]
 length,width=num(row['length_ft']),num(row['width_ft'])
 if any(v is None for v in ends):
  exceptions.append({'airport':row['airport_ident'],'runway':row['le_ident']+'/'+row['he_ident'],'disposition':'Airport locator present; runway not invented because endpoints unavailable','source_row_id':row['id']});continue
 e0,n0=geography.project(ends[0],ends[1]);e1,n1=geography.project(ends[2],ends[3]);distance=math.hypot(e1-e0,n1-n0)
 if not 5<=distance<=8000:exceptions.append({'airport':row['airport_ident'],'source_row_id':row['id'],'disposition':'Invalid runway endpoint distance; locator retained'});continue
 airport['runways'].append({'id':int(row['id']),'name':row['le_ident']+'/'+row['he_ident'],'a':[e0,n0],'b':[e1,n1],'a_latlon':ends[:2],'b_latlon':ends[2:],'width_m':width*.3048 if width is not None else None,'published_length_m':length*.3048 if length is not None else None,'lighted':row['lighted']=='1','surface':row['surface'],'a_elevation_m':num(row.get('le_elevation_ft'))*.3048 if num(row.get('le_elevation_ft')) is not None else airport['published_elevation_m'],'b_elevation_m':num(row.get('he_elevation_ft'))*.3048 if num(row.get('he_elevation_ft')) is not None else airport['published_elevation_m'],'le_displaced_m':(num(row.get('le_displaced_threshold_ft')) or 0)*.3048,'he_displaced_m':(num(row.get('he_displaced_threshold_ft')) or 0)*.3048})
counts={k:sum(x['region']==k for x in airports.values()) for k in cfg['regions']}
out=w/'SceneryRuntime/Airports';out.mkdir(parents=True,exist_ok=True)
j={'schema':1,'complete':True,'regions':cfg['regions'],'airports':list(airports.values()),'by_region':counts,'runway_count':sum(len(x['runways']) for x in airports.values()),'locator_range_m':cfg['airports']['locator_range_m'],'locator_policy':'Simulator assistance, including unlit airports; not a real approach lighting claim. Weather and terrain limit visibility.','source_files':{name:read((s/name).with_suffix('.source.json')) for name in ('airports.csv','runways.csv','regions.csv')},'exceptions':exceptions}
write(s/'base-index.json',j);write(out/'index.json',j);result(w,'airports',airports=len(airports),runways=j['runway_count'],by_region=counts,geometry_exceptions=len(exceptions),index_sha256=sha(out/'index.json'))
print(json.dumps(read(w/'results/airports.json')),flush=True)
