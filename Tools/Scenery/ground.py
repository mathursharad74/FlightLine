"""Full profile-region measured terrain, preserving accepted finite core heights."""
from common import *
import math,time,threading,concurrent.futures as cf,importlib.util
a,cfg=arguments();w=a.workspace;sys.path.insert(0,str(PROJECT/'Tools/CityPython'))
import numpy as np,rasterio,shapely
from shapely.geometry import shape,box,mapping
from shapely.ops import unary_union
from rasterio.warp import reproject,Resampling,transform_bounds
from rasterio.windows import from_bounds,Window
from rasterio.transform import from_origin
from rasterio.features import rasterize
s=w/'SourceAssets/RegionalCities';o=w/'SceneryRuntime/RegionalCities/Ground';cache=w/'SourceAssets/RegionalTowns/ground-sources';cache.mkdir(parents=True,exist_ok=True)
regions={x['properties']['code']:shape(x['geometry']) for x in read(s/'scenery-regions.geojson')['features']};ca_codes={x.split('-')[1] for x in cfg['regions'] if x.startswith('CA-')}
usa=unary_union([v for k,v in regions.items() if k not in ca_codes]);can=unary_union([v for k,v in regions.items() if k in ca_codes]);legal=unary_union(list(regions.values()));newlegal=unary_union([regions[x.split('-')[1]] for x in cfg['add_regions']])
for g in [*regions.values(),usa,can,newlegal]:shapely.prepare(g)
core_root=w/'SceneryRuntime/Northeast';core={tuple(x['key']):x for x in read(core_root/'index.json')['tiles']};prior=read(o/'index.json');rows={tuple(x['key']):x for x in prior['tiles']}
needed=set()
for code,g in regions.items():
 x0,y0,x1,y1=g.bounds
 for x in range(math.floor(x0*8),math.ceil(x1*8)):
  for y in range(math.floor(y0*8),math.ceil(y1*8)):
   tile=box(x/8,y/8,(x+1)/8,(y+1)/8)
   if g.contains(tile) or (g.intersects(tile) and g.intersection(tile).area>1e-10):needed.add((x,y))
jobs=[]
for k in sorted(needed):
 tile=box(k[0]/8,k[1]/8,(k[0]+1)/8,(k[1]+1)/8)
 if k in rows:continue
 overlay=k in core and newlegal.intersects(tile)
 if k in core and not overlay:continue
 jobs.append((k,usa.intersects(tile),can.intersects(tile),overlay))
write(w/'SourceAssets/RegionalTowns/ground-plan.json',{'occupied_keys':[], 'full_region_terrain':True,'required_tiles':len(needed),'new_or_border_overlay_tiles':len(jobs),'keys':[{'key':list(k),'us':u,'canada':c,'overlay_core':b} for k,u,c,b in jobs]})
print('MEASURED_GROUND_PLAN',len(needed),'required',len(jobs),'new/overlay',flush=True)
spec=importlib.util.spec_from_file_location('elevation_download',PROJECT/'Tools/prepare_northeast_elevation.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
us_sources={}
for x,y in sorted({(math.floor(k[0]/8),math.floor(k[1]/8)) for k,u,_,_ in jobs if u}):
 name=f'n{y+1:02d}w{abs(x):03d}';p=w/'SourceAssets/Northeast/usgs-1arcsecond'/f'USGS_1_{name}.tif';mod.download(f'{mod.BASE}/{name}/USGS_1_{name}.tif',p);us_sources[(x,y)]=p
CDEM='https://datacube-prod-data-public.s3.ca-central-1.amazonaws.com/store/elevation/cdem-cdsm/cdem/cdem-canada-dem.tif';local=threading.local()
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT='90',CPL_VSIL_CURL_CACHE_SIZE='128000000')
def resample(p,x,y):
 arr=np.full((451,451),np.nan,np.float32)
 with rasterio.open(p) as ds:reproject(rasterio.band(ds,1),arr,src_transform=ds.transform,src_crs=ds.crs,src_nodata=ds.nodata,dst_transform=from_origin(x/8-1/7200,(y+1)/8+1/7200,1/3600,1/3600),dst_crs=4326,dst_nodata=np.nan,resampling=Resampling.bilinear,num_threads=1)
 arr=np.flipud(arr).copy();arr[(arr<-450)|(arr>9000)|(~np.isfinite(arr))]=np.nan;return arr
def cdem_source(x,y):
 p=cache/f'{x}_{y}-cdem.tif'
 if p.exists():return p
 if not hasattr(local,'dem'):local.dem=rasterio.open('/vsicurl/'+CDEM)
 ds=local.dem;bounds=transform_bounds(4326,ds.crs,x/8-.002,y/8-.002,(x+1)/8+.002,(y+1)/8+.002,densify_pts=21);window=from_bounds(*bounds,ds.transform).round_offsets().round_lengths().intersection(Window(0,0,ds.width,ds.height));data=ds.read(1,window=window)
 tmp=p.with_suffix('.partial.tif')
 with rasterio.open(tmp,'w',driver='GTiff',height=data.shape[0],width=data.shape[1],count=1,dtype=data.dtype,crs=ds.crs,transform=ds.window_transform(window),nodata=ds.nodata,compress='deflate',tiled=True) as dst:dst.write(data,1)
 tmp.replace(p);write(p.with_suffix('.source.json'),{'url':CDEM,'sha256':sha(p),'vertical_datum':'CGVD28','source_period':'1945-2011','license':'Open Government Licence Canada'});return p
def errors(arr):
 result={'1':0.}
 for step in (3,9,25,75):
  g=arr[::step,::step];coords=np.arange(451)/step;i=np.minimum(coords.astype(int),g.shape[0]-2);f=coords-i;xx,yy=np.meshgrid(i,i);u,v=np.meshgrid(f,f);aa=g[yy,xx];bb=g[yy,xx+1];cc=g[yy+1,xx];dd=g[yy+1,xx+1];approx=np.where(u+v<=1,aa+(bb-aa)*u+(cc-aa)*v,dd+(cc-dd)*(1-u)+(bb-dd)*(1-v));valid=np.isfinite(arr)&np.isfinite(approx);result[str(step)]=float(np.max(np.abs(arr[valid]-approx[valid]))) if valid.any() else 0.
 return result
def build(job):
 (x,y),us,ca,overlay=job;k=(x,y);name=f'{x}_{y}';p=o/'elevation'/f'{name}.f32';meta=p.with_suffix('.json')
 if p.exists() and meta.exists():
  old=read(meta)
  if old.get('pipeline_ground_version')==1 and old['sha256']==sha(p):return old
 for attempt in range(4):
  try:
   arr=np.full((451,451),np.nan,np.float32);datum=np.zeros(arr.shape,np.uint8);sources=[]
   if overlay:
    arr=np.fromfile(core_root/core[k]['file'],dtype='<f4').reshape(451,451).copy();datum[np.isfinite(arr)]=1
   if us:
    src=us_sources[(math.floor(x/8),math.floor(y/8))];a=resample(src,x,y);take=~np.isfinite(arr)&np.isfinite(a);arr[take]=a[take];datum[take]=1;sources.append({'file':str(src.relative_to(w)),'datum':'NAVD88'})
   if ca:
    src=cdem_source(x,y);a=resample(src,x,y);take=~np.isfinite(arr)&np.isfinite(a);arr[take]=a[take];datum[take]=2;sources.append({'file':str(src.relative_to(w)),'datum':'CGVD28'})
   p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix('.partial');tmp.write_bytes(arr.astype('<f4').tobytes());tmp.replace(p)
   mp=o/'landmask'/f'{name}.u8';mp.parent.mkdir(exist_ok=True);mp.write_bytes(np.isfinite(arr).astype(np.uint8).tobytes());dp=o/'datum-mask'/f'{name}.u8';dp.parent.mkdir(exist_ok=True);dp.write_bytes(datum.tobytes());valid=np.isfinite(arr);values={int(v) for v in np.unique(datum) if v}
   row={'key':[x,y],'file':f'elevation/{name}.f32','landmask_file':f'landmask/{name}.u8','datum_mask_file':f'datum-mask/{name}.u8','datum_mask_sha256':sha(dp),'vertical_datum':('NAVD88' if values=={1} else 'CGVD28' if values=={2} else 'Explicit per-sample NAVD88/CGVD28; not harmonized'),'grid':451,'source_file':sources[-1]['file'] if sources else None,'source_files':sources,'sha256':sha(p),'landmask_sha256':sha(mp),'valid_samples':int(valid.sum()),'nodata_samples':int((~valid).sum()),'min_m':float(arr[valid].min()) if valid.any() else None,'max_m':float(arr[valid].max()) if valid.any() else None,'replace_core':overlay,'preserved_core_finite_samples':int((datum==1).sum()) if overlay else 0,'peak_error_m':errors(arr),'pipeline_ground_version':1}
   write(meta,row);return row
  except Exception as e:
   print('GROUND_RETRY',name,attempt,str(e)[:160],flush=True)
   if attempt==3:raise
   time.sleep(2**attempt)
with rasterio.Env(GDAL_CACHEMAX=256*1024*1024):
 with cf.ThreadPoolExecutor(max_workers=cfg['workers']['ground']) as pool:
  for count,row in enumerate(pool.map(build,jobs),1):
   rows[tuple(row['key'])]=row
   if count%20==0:write(w/'ground-progress.json',{'done':count,'total':len(jobs)});print('GROUND_COMPLETE',count,'/',len(jobs),flush=True)
prior.update(complete_acquisition=True,town_support_complete=True,full_profile_regions=True,regions=cfg['regions'],tiles=[rows[k] for k in sorted(rows)],scope='Measured full requested-region tile coverage; source nodata remains explicit; per-sample source datums not harmonized')
write(o/'index.json',prior);result(w,'ground',supplemental_tiles=len(rows),required_tiles=len(needed),index_sha256=sha(o/'index.json'));print('ALL_GROUND_COMPLETE',len(rows),flush=True)
