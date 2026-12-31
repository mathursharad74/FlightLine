"""Supplement missing public airport endpoints using attributed mapped geometry."""
from common import *
import concurrent.futures as cf,math,time,re,csv,collections
a,cfg=arguments();w=a.workspace;sys.path.insert(0,str(PROJECT/'Tools/CityPython'))
import pyarrow as pa,pyarrow.parquet as pq,pyarrow.compute as pc,shapely
from shapely.geometry import shape,Point,LineString
from shapely.strtree import STRtree
from shapely.ops import transform,unary_union
from pyproj import CRS,Transformer
from overturemaps import core
pa.set_cpu_count(2);pa.set_io_thread_count(3)
s=w/'SourceAssets/RegionalCities';dest=w/'SourceAssets/AirportInfrastructure';dest.mkdir(exist_ok=True)
plan=read(s/'urban-acquisition-plan.json')['regions'];release=cfg['overture_release'];classes=['runway','airstrip','helipad','airport','international_airport','military_airport','municipal_airport','apron','taxiway']
def acquire(reg):
 p=dest/(reg['key']+'.parquet');meta=p.with_suffix('.source.json')
 if p.exists() and meta.exists():
  m=read(meta)
  if m['release']==release and m['bbox']==reg['bbox'] and sha(p)==m['sha256']:return m
 for attempt in range(4):
  try:
   query=core._prepare_query('infrastructure',reg['bbox'],release,connect_timeout=25,request_timeout=90)
   if query is None:
    from overturemaps.models import BBox
    files=core._get_files_from_stac('base','infrastructure',BBox(*reg['bbox']),release)
    if files is None or len(files):raise RuntimeError('Infrastructure source unavailable; empty query not independently verified')
    table=pa.table({'id':pa.array([],pa.string()),'geometry':pa.array([],pa.binary()),'class':pa.array([],pa.string())})
   else:
    ds,fil=query;fil=fil&pc.field('class').isin(classes);cols=[x for x in ('id','geometry','class','subtype','surface','names','source_tags','sources') if x in ds.schema.names];table=ds.to_table(columns=cols,filter=fil)
   tmp=p.with_suffix('.partial');pq.write_table(table,tmp,compression='zstd');tmp.replace(p);m={'release':release,'bbox':reg['bbox'],'rows':len(table),'file':p.name,'sha256':sha(p),'license':'ODbL1.0; retained feature source attribution'};write(meta,m);return m
  except Exception:
   if attempt==3:raise
   time.sleep(2**attempt)
records={};sources=[]
with cf.ThreadPoolExecutor(max_workers=2) as pool:
 for n,m in enumerate(pool.map(acquire,plan),1):
  sources.append(m)
  for row in pq.read_table(dest/m['file']).to_pylist():records[row['id']]=row
  if n%20==0:print('AIRFIELD_SOURCE',n,'/',len(plan),'features',len(records),flush=True)
index=read(w/'SourceAssets/Airports/base-index.json');airports=index['airports']
raw_runways=collections.defaultdict(list)
for rw in csv.DictReader((w/'SourceAssets/Airports/runways.csv').open(encoding='utf-8-sig')):
 if rw['closed']!='1':raw_runways[rw['airport_ident']].append(rw)
def refkey(v):
 parts=re.split(r'[/\-\s]+',v.strip().upper());clean=[]
 for q in parts:
  m=re.fullmatch(r'(\d+)([LRC]?)',q)
  if m:clean.append(str(int(m[1]))+m[2])
 return tuple(sorted(clean)) if len(clean)==2 else ()
proj=Transformer.from_crs(4326,CRS.from_proj4('+proj=aeqd +lat_0=42.35105816666667 +lon_0=-71.01179388888889 +y_0=-800 +ellps=WGS84 +units=m'),always_xy=True)
points=[Point(x['east_m'],x['north_m']) for x in airports];tree=STRtree(points);mapped=filled=0;unassigned=[];airport_boundaries=[]
def tags(row):
 q=row.get('source_tags') or {};return dict(q) if not isinstance(q,dict) else q
for row in records.values():
 if row['class'] in ('airport','international_airport','military_airport','municipal_airport'):
  g=shapely.from_wkb(row['geometry'])
  if g.geom_type in ('Polygon','MultiPolygon'):airport_boundaries.append((shapely.transform(g,proj.transform,interleaved=False),tags(row)))
boundary_tree=STRtree([x[0] for x in airport_boundaries])
for row in records.values():
 if row['class'] not in ('runway','airstrip','helipad'):continue
 tag=tags(row)
 if any(k.startswith(('abandoned','disused','razed')) for k in tag):continue
 raw=shapely.from_wkb(row['geometry']);g=shapely.transform(raw,proj.transform,interleaved=False)
 if g.is_empty:continue
 pos=g.centroid;ids=list(tree.query(pos.buffer(5000)));candidates=[]
 for i in ids:
  airport=airports[int(i)]
  if (row['class']=='helipad')!=(airport['type']=='heliport'):continue
  if row['class']!='helipad' and airport['type'] not in ('small_airport','medium_airport','large_airport','seaplane_base'):continue
  score=pos.distance(points[int(i)])
  for bi in boundary_tree.query(pos):
   boundary,bt=airport_boundaries[int(bi)]
   if boundary.covers(pos) and boundary.covers(points[int(i)]):score*=.1
  candidates.append((score,int(i)))
 if not candidates:unassigned.append(row['id']);continue
 airport=airports[min(candidates)[1]];width=None
 if g.geom_type=='LineString':
  aa,bb=g.coords[0],g.coords[-1]
 elif g.geom_type in ('Polygon','MultiPolygon'):
  rect=g.minimum_rotated_rectangle;v=list(rect.exterior.coords)[:4];lengths=[math.dist(v[i],v[(i+1)%4]) for i in range(4)];i=max(range(4),key=lambda i:lengths[i]);length=lengths[i];width=lengths[(i+1)%4];ux=(v[(i+1)%4][0]-v[i][0])/length;uy=(v[(i+1)%4][1]-v[i][1])/length;ce=rect.centroid;aa=(ce.x-ux*length/2,ce.y-uy*length/2);bb=(ce.x+ux*length/2,ce.y+uy*length/2)
 else:continue
 length=math.dist(aa,bb)
 if not 5<=length<=8000:continue
 ref=tag.get('ref') or (row.get('names') or {}).get('primary') or 'Mapped '+row['class'];surface=row.get('surface') or tag.get('surface') or 'UNK'
 match=None
 for rw in airport['runways']:
  oldline=LineString([rw['a'],rw['b']]);newline=LineString([aa,bb])
  if oldline.buffer(20).intersection(newline).length>=.7*min(oldline.length,newline.length):match=rw;break
 if match:
  match['mapped_geometry_source_id']=row['id']
  if match['width_m'] is None and width is not None:match.update(width_m=width,width_source='Mapped polygon minimum rotated rectangle')
  continue
 meta=None
 for candidate in raw_runways[airport['ident']]:
  if refkey(ref) and refkey(ref)==refkey(candidate['le_ident']+'/'+candidate['he_ident']):meta=candidate;break
 if meta is None and len(raw_runways[airport['ident']])==1 and not airport['runways']:meta=raw_runways[airport['ident']][0]
 if width is None:
  text=str(tag.get('width',''));m=re.match(r'^\s*(\d+(?:\.\d+)?)\s*(.*)$',text)
  if m:width=float(m[1])*(.3048 if 'ft' in m[2] or "'" in m[2] else 1)
 if meta and meta['width_ft']:
  try:width=float(meta['width_ft'])*.3048
  except ValueError:pass
 if width is not None and not 2<=width<=300:width=None
 rw={'id':'overture:'+row['id'],'name':ref,'a':list(aa),'b':list(bb),'width_m':width,'published_length_m':None,'mapped_length_m':length,'lighted':meta['lighted']=='1' if meta else str(tag.get('lit','')).lower()=='yes','surface':meta['surface'] if meta else surface,'a_elevation_m':None,'b_elevation_m':None,'le_displaced_m':0,'he_displaced_m':0,'geometry_source':'Overture mapped '+raw.geom_type+'; polygon axis is a geometric approximation, not surveyed thresholds','source_id':row['id'],'sources':row.get('sources')}
 if meta:
  rw['metadata_source_row_id']=meta['id']
  for issue in index['exceptions']:
   if issue.get('source_row_id')==meta['id']:issue['mapped_geometry_resolution']=row['id']
 airport['runways'].append(rw);mapped+=1
index.update(airports=airports,runway_count=sum(len(x['runways']) for x in airports),mapped_added_runways=mapped,infrastructure_sources=sources,license='OurAirports public domain combined with Overture-derived ODbL1.0 geometry; feature sources retained',unassigned_infrastructure=unassigned)
write(dest/'enriched-index.json',index);write(w/'SceneryRuntime/Airports/index.json',index);result(w,'airfield_geometry',mapped_additional_runways=mapped,total_runways=index['runway_count'],infrastructure_features=len(records),unassigned=len(unassigned),index_sha256=sha(w/'SceneryRuntime/Airports/index.json'))
print(json.dumps(read(w/'results/airfield_geometry.json')),flush=True)
