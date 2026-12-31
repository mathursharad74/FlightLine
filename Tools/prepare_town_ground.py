"""Measured supplemental ground beneath all mapped town buildings, with one-tile approach halo."""
from pathlib import Path
import sys,json,math,hashlib,time,concurrent.futures as cf,importlib.util,threading,os
r=Path(__file__).resolve().parents[1];sys.path.insert(0,str(r/'Tools/CityPython'));sys.stdout.reconfigure(encoding='utf-8')
import numpy as np,pyarrow.parquet as pq,shapely,rasterio
from shapely.geometry import shape,box
from shapely.ops import unary_union
from rasterio.warp import reproject,Resampling,transform_bounds
from rasterio.windows import from_bounds
from rasterio.transform import from_origin
s=r/'SourceAssets/RegionalCities';t=r/'SourceAssets/RegionalTowns';o=r/'SceneryRuntime/RegionalCities/Ground';cache=t/'ground-sources';cache.mkdir(exist_ok=True)
report=json.loads((s/'acquisition-report.json').read_text(encoding='utf-8'));assert report['complete']
partial='--partial' in sys.argv
plan=[x for x in json.loads((s/'urban-acquisition-plan.json').read_text(encoding='utf-8'))['regions'] if x['key'].startswith('towns-')]
usa=unary_union([shape(x['geometry']) for x in json.loads((s/'six-state-boundaries.geojson').read_text(encoding='utf-8'))['features']]);qc=unary_union([shapely.from_wkb(x['geometry']) for x in pq.read_table(s/'canada-provinces.parquet',columns=['region','geometry']).to_pylist() if x['region']=='CA-QC']);legal=unary_union([usa,qc])
existing={tuple(x['key']) for x in json.loads((r/'SceneryRuntime/Northeast/index.json').read_text(encoding='utf-8'))['tiles']};prior=json.loads((o/'index.json').read_text(encoding='utf-8'));rows={tuple(x['key']):x for x in prior['tiles']};needed=set()
for i,reg in enumerate(plan):
 if partial and not all((s/'overture'/(reg['key']+'-'+kind+'.parquet')).exists() for kind in ['building','building_part']):continue
 clip=shape(reg['query_union']);shapely.prepare(clip)
 for kind in ['building','building_part']:
  for batch in pq.ParquetFile(s/'overture'/(reg['key']+'-'+kind+'.parquet')).iter_batches(columns=['geometry'],batch_size=32768):
   gs=shapely.from_wkb(batch.column(0).to_pylist());pts=shapely.point_on_surface(gs);keep=shapely.covers(clip,pts);xs=shapely.get_x(pts[keep]);ys=shapely.get_y(pts[keep])
   for x,y in set(zip(np.floor(xs*8).astype(int),np.floor(ys*8).astype(int))):needed.add((int(x),int(y)))
 if i%10==0:print('GROUND_SCAN',i,len(plan),'occupied',len(needed),flush=True)
occupied=set(needed)
for x,y in occupied:
 for dx in [-1,0,1]:
  for dy in [-1,0,1]:
   k=(x+dx,y+dy)
   if legal.intersects(box(k[0]/8,k[1]/8,(k[0]+1)/8,(k[1]+1)/8)):needed.add(k)
jobs={k:('CGVD28' if qc.intersects(box(k[0]/8,k[1]/8,(k[0]+1)/8,(k[1]+1)/8)) else 'NAVD88') for k in needed if k not in existing and k not in rows}
(t/'ground-plan.json').write_text(json.dumps({'occupied_keys':[list(k) for k in sorted(occupied)],'partial_scan':partial,'occupied_building_tiles':len(occupied),'support_halo_tiles':len(needed),'new_tiles':len(jobs),'keys':[{'key':list(k),'datum':v} for k,v in sorted(jobs.items())]},indent=2),encoding='utf-8');print('TOWN_GROUND_PLAN',len(jobs),'new tiles',flush=True)
spec=importlib.util.spec_from_file_location('town_usgs',r/'Tools/prepare_northeast_elevation.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,d):p.write_text(json.dumps(d,indent=2,allow_nan=False),encoding='utf-8')
us={}
for x,y in sorted({(math.floor(k[0]/8),math.floor(k[1]/8)) for k,v in jobs.items() if v=='NAVD88'}):
 name=f'n{y+1:02d}w{abs(x):03d}';p=r/'SourceAssets/Northeast/usgs-1arcsecond'/f'USGS_1_{name}.tif';mod.download(f'{mod.BASE}/{name}/USGS_1_{name}.tif',p);us[(x,y)]=p
local=threading.local()
os.environ.setdefault('GDAL_DISABLE_READDIR_ON_OPEN','EMPTY_DIR');os.environ.setdefault('GDAL_HTTP_TIMEOUT','90')
def remote_cdem():
 if not hasattr(local,'dem'):local.dem=rasterio.open('/vsicurl/'+CDEM)
 return local.dem
CDEM='https://datacube-prod-data-public.s3.ca-central-1.amazonaws.com/store/elevation/cdem-cdsm/cdem/cdem-canada-dem.tif'
def build(item):
 (x,y),datum=item;name=f'{x}_{y}';p=o/'elevation'/(name+'.f32');meta=p.with_suffix('.json')
 if p.exists() and meta.exists():
  q=json.loads(meta.read_text(encoding='utf-8'));q['landmask_sha256']=sha(o/q['landmask_file']);return q
 source=us[(math.floor(x/8),math.floor(y/8))] if datum=='NAVD88' else cache/(name+'-cdem.tif')
 for attempt in range(4):
  try:
   if datum=='CGVD28' and not source.exists():
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT=90,GDAL_CACHEMAX=64):
     if True:
      ds=remote_cdem()
      bounds=transform_bounds(4326,ds.crs,x/8-.002,y/8-.002,(x+1)/8+.002,(y+1)/8+.002,densify_pts=21);w=from_bounds(*bounds,ds.transform).round_offsets().round_lengths();a=ds.read(1,window=w);profile={'driver':'GTiff','height':a.shape[0],'width':a.shape[1],'count':1,'dtype':a.dtype,'crs':ds.crs,'transform':ds.window_transform(w),'nodata':ds.nodata,'compress':'deflate','tiled':True}
      with rasterio.open(source.with_suffix('.partial.tif'),'w',**profile) as dst:dst.write(a,1)
    source.with_suffix('.partial.tif').replace(source);dump(source.with_suffix('.source.json'),{'url':CDEM,'vertical_datum':'CGVD28','source_crs':'EPSG3979','source_period':'1945-2011','sha256':sha(source),'license':'Open Government Licence Canada'})
   a=np.full((451,451),np.nan,dtype=np.float32)
   with rasterio.open(source) as ds:reproject(rasterio.band(ds,1),a,src_transform=ds.transform,src_crs=ds.crs,src_nodata=ds.nodata,dst_transform=from_origin(x/8-1/7200,(y+1)/8+1/7200,1/3600,1/3600),dst_crs=4326,dst_nodata=np.nan,resampling=Resampling.bilinear,num_threads=1)
   a=np.flipud(a).copy();a[(a<-100)|(a>3000)|(~np.isfinite(a))]=np.nan;p.parent.mkdir(exist_ok=True);p.write_bytes(a.astype('<f4').tobytes());mp=o/'landmask'/(name+'.u8');mp.parent.mkdir(exist_ok=True);valid=np.isfinite(a);mp.write_bytes(valid.astype(np.uint8).tobytes());q={'key':[x,y],'file':'elevation/'+name+'.f32','landmask_file':'landmask/'+name+'.u8','grid':451,'vertical_datum':datum,'display_datum_note':'Explicit native orthometric source height; CGVD28/NAVD88 harmonization pending','source_file':str(source.relative_to(r)),'sha256':sha(p),'landmask_sha256':sha(mp),'valid_samples':int(valid.sum()),'nodata_samples':int((~valid).sum()),'min_m':float(a[valid].min()) if valid.any() else None,'max_m':float(a[valid].max()) if valid.any() else None};dump(meta,q);return q
  except Exception:
   if attempt==3:raise
   time.sleep(2**attempt)
with cf.ThreadPoolExecutor(max_workers=5) as pool:
 fs=[pool.submit(build,j) for j in sorted(jobs.items())]
 for i,f in enumerate(cf.as_completed(fs)):
  q=f.result();rows[tuple(q['key'])]=q
  if i%20==0:print('TOWN_GROUND',i+1,'/',len(jobs),flush=True)
prior.update(town_support_complete=not partial,tiles=[rows[k] for k in sorted(rows)],scope='Six-state context plus measured ground under mapped Quebec buildings and one-tile approach buffers; uninhabited Quebec interior not a complete province terrain pack');dump(o/'index.json',prior)
print('TOWN_GROUND_COMPLETE',len(rows),flush=True)
