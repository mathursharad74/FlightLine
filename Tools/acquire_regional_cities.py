"""Pinned, resumable Overture acquisition for the explicit major urban inventory."""
from pathlib import Path
import sys,json,math,hashlib,time,concurrent.futures as cf
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'Tools/CityPython'));sys.stdout.reconfigure(encoding='utf-8')
from shapely.geometry import box,mapping
from shapely.ops import unary_union
from overturemaps import core
import pyarrow as pa,pyarrow.parquet as pq
pa.set_cpu_count(2);pa.set_io_thread_count(4)
S=R/'SourceAssets/RegionalCities';D=S/'overture';D.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):p.write_text(json.dumps(d,indent=2,ensure_ascii=False),encoding='utf-8')
inv=json.loads((S/'city-inventory.json').read_text(encoding='utf-8'));cities=inv['cities']
for c in cities:
 if c['geoname_id']==5128581:c['radius_km']=32
# Derive connected urban download envelopes, keeping individual inventory identities.
rect=[]
for c in cities:
 dy=c['radius_km']/111.1;dx=dy/math.cos(math.radians(c['lat']));rect.append(box(c['lon']-dx,c['lat']-dy,c['lon']+dx,c['lat']+dy))
union=unary_union(rect);regions=list(union.geoms) if hasattr(union,'geoms') else [union];regions.sort(key=lambda g:g.bounds)
plan=[]
for i,g in enumerate(regions):
 ids=[c['geoname_id'] for c,b in zip(cities,rect) if g.intersects(b)];names=[c['name'] for c in cities if c['geoname_id'] in ids]
 plan.append({'key':f'urban-{i:03d}','bbox':list(g.bounds),'city_ids':ids,'names':names,'query_union':mapping(g)})
if (S/'urban-acquisition-plan.json').exists() and json.loads((S/'urban-acquisition-plan.json').read_text(encoding='utf-8')).get('stable_cache_keys'):
 plan=json.loads((S/'urban-acquisition-plan.json').read_text(encoding='utf-8'))['regions']
else:
 save(S/'city-inventory.json',inv);save(S/'urban-acquisition-plan.json',{'city_centers':len(cities),'urban_clusters':len(plan),'regions':plan})
release=json.loads((S/'overture-release.json').read_text(encoding='utf-8'))['release'];print('ACQUISITION_PLAN',len(cities),'centers',len(plan),'clusters',release,flush=True)
def acquire(job):
 reg,kind=job;p=D/f"{reg['key']}-{kind}.parquet";meta=p.with_suffix('.source.json')
 if p.exists() and meta.exists():
  m=json.loads(meta.read_text(encoding='utf-8'))
  if m['release']==release and m['bbox']==reg['bbox'] and sha(p)==m['sha256']:return m
 if p.exists():p.unlink() # Detach a cached source link before replacing invalid input.
 for attempt in range(4):
  try:
   result=core._prepare_query(kind,reg['bbox'],release,connect_timeout=25,request_timeout=90)
   if result is None:
    from overturemaps.models import BBox
    files=core._get_files_from_stac(core.type_theme_map[kind],kind,BBox(*reg['bbox']),release)
    if files is None or len(files):raise RuntimeError('Query failed without verified empty STAC intersection')
    template=next(D.glob('urban-*-'+kind+'.parquet'));pq.write_table(pq.read_schema(template).empty_table(),p,compression='zstd')
    m={'file':str(p.relative_to(S)),'kind':kind,'release':release,'bbox':reg['bbox'],'rows':0,'sha256':sha(p),'license':'ODbL1.0; individual sources retained','query_union':reg['query_union'],'city_ids':reg['city_ids'],'empty_reason':'Pinned STAC index has no intersecting source files'};save(meta,m);return m
   ds,fil=result;cols=[c for c in ['id','geometry','height','min_height','num_floors','class','subtype','roof_shape','roof_height','has_parts','building_id','sources','names','is_underground','facade_color','facade_material','roof_color','roof_material'] if c in ds.schema.names]
   if kind=='water':cols=[c for c in ['id','geometry','class','subtype','sources','names','level','is_salt'] if c in ds.schema.names]
   writer=None;count=0;tmp=p.with_suffix('.partial')
   try:
    for b in ds.to_batches(columns=cols,filter=fil,batch_size=32768,batch_readahead=1,fragment_readahead=1):
     if writer is None:writer=pq.ParquetWriter(tmp,b.schema,compression='zstd')
     writer.write_batch(b);count+=b.num_rows
    if writer is None:
     t=ds.head(0,columns=cols);pq.write_table(t,tmp,compression='zstd')
   finally:
    if writer:writer.close()
   tmp.replace(p);m={'file':str(p.relative_to(S)),'kind':kind,'release':release,'bbox':reg['bbox'],'rows':count,'sha256':sha(p),'license':'ODbL1.0; individual sources retained','query_union':reg['query_union'],'city_ids':reg['city_ids']};save(meta,m);return m
  except Exception as e:
   print('RETRY',reg['key'],kind,attempt,str(e)[:200],flush=True)
   if attempt==3:raise
   time.sleep(2**attempt)
jobs=[(reg,k) for reg in plan for k in ['building','building_part','water']];done=[];errors=[]
with cf.ThreadPoolExecutor(max_workers=3) as pool:
 futures={pool.submit(acquire,j):j for j in jobs}
 for f in cf.as_completed(futures):
  try:
   m=f.result();done.append(m);print('ACQUIRED',len(done),'/',len(jobs),m['file'],m['rows'],flush=True)
  except Exception as e:errors.append({'job':futures[f][0]['key'],'kind':futures[f][1],'error':str(e)});print('FAILED',errors[-1],flush=True)
save(S/'acquisition-report.json',{'complete':not errors,'release':release,'files':done,'errors':errors})
if errors:raise RuntimeError(f'{len(errors)} acquisition failures; do not claim all-city coverage')
print('ALL_URBAN_SOURCES_ACQUIRED',len(done),flush=True)
