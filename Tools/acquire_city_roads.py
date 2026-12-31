"""Acquire mapped city streets for original cartographic ground shading."""
from pathlib import Path
import sys,json,hashlib,time,concurrent.futures as cf
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'Tools/CityPython'));sys.stdout.reconfigure(encoding='utf-8')
from overturemaps import core
import pyarrow as pa,pyarrow.compute as pc,pyarrow.parquet as pq
pa.set_cpu_count(2);pa.set_io_thread_count(3);S=R/'SourceAssets/RegionalCities';D=S/'overture';release=json.loads((S/'overture-release.json').read_text(encoding='utf-8'))['release'];regions=json.loads((S/'urban-acquisition-plan.json').read_text(encoding='utf-8'))['regions']
def acquire(reg):
 p=D/(reg['key']+'-segment.parquet');m=p.with_suffix('.source.json')
 if p.exists() and m.exists():
  cached=json.loads(m.read_text(encoding='utf-8'))
  if cached['release']==release and cached['bbox']==reg['bbox'] and hashlib.sha256(p.read_bytes()).hexdigest()==cached['sha256']:return cached
 if p.exists():p.unlink()
 for attempt in range(4):
  try:
   result=core._prepare_query('segment',reg['bbox'],release,connect_timeout=25,request_timeout=90)
   if result is None:
    from overturemaps.models import BBox
    files=core._get_files_from_stac('transportation','segment',BBox(*reg['bbox']),release)
    if files is None or len(files):raise RuntimeError('Road query failed without verified empty source intersection')
    t=pq.read_schema(next(D.glob('urban-*-segment.parquet'))).empty_table()
   else:
    ds,fil=result;fil=fil & (pc.field('subtype')=='road') & pc.field('class').isin(['motorway','trunk','primary','secondary','tertiary','residential','service','unclassified','living_street']);cols=['id','geometry','class','subclass','width_rules','road_flags','level_rules','sources'];t=ds.to_table(columns=cols,filter=fil)
   pq.write_table(t,p.with_suffix('.partial'),compression='zstd');p.with_suffix('.partial').replace(p);row={'file':str(p.relative_to(S)),'release':release,'bbox':reg['bbox'],'rows':len(t),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'license':'ODbL1.0'};m.write_text(json.dumps(row,indent=2),encoding='utf-8');return row
  except Exception:
   if attempt==3:raise
   time.sleep(2**attempt)
rows=[]
with cf.ThreadPoolExecutor(max_workers=2) as pool:
 for f in cf.as_completed([pool.submit(acquire,g) for g in regions]):
  row=f.result();rows.append(row);print('ROADS',len(rows),'/',len(regions),row['file'],row['rows'],flush=True)
(S/'roads-acquisition-report.json').write_text(json.dumps({'complete':True,'files':rows},indent=2),encoding='utf-8')
