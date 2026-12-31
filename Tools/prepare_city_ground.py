"""City-support terrain only: USGS NAVD88 and explicit Canadian CGVD28 source heights."""
from pathlib import Path
import sys,json,math,hashlib,urllib.request,time,concurrent.futures as cf,importlib.util
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'Tools/CityPython'));sys.stdout.reconfigure(encoding='utf-8')
import numpy as np,rasterio
from rasterio.warp import reproject,Resampling,transform_bounds
from rasterio.windows import from_bounds
from rasterio.transform import from_origin
from shapely.geometry import shape,box
from shapely.ops import unary_union
import pyarrow.parquet as pq
S=R/'SourceAssets/RegionalCities';O=R/'SceneryRuntime/RegionalCities/Ground';O.mkdir(parents=True,exist_ok=True);(S/'ground-sources').mkdir(exist_ok=True)
core=json.loads((R/'SceneryRuntime/Northeast/index.json').read_text(encoding='utf-8'));existing={tuple(x['key']) for x in core['tiles']};plan=json.loads((S/'urban-acquisition-plan.json').read_text(encoding='utf-8'))['regions'];cities={x['geoname_id']:x for x in json.loads((S/'city-inventory.json').read_text(encoding='utf-8'))['cities']}
usa=unary_union([shape(x['geometry']) for x in json.loads((S/'six-state-boundaries.geojson').read_text(encoding='utf-8'))['features']]);qc=unary_union([__import__('shapely').from_wkb(x['geometry']) for x in pq.read_table(S/'canada-provinces.parquet',columns=['geometry','region']).to_pylist() if x['region']=='CA-QC'])
keys={};citybounds={}
for reg in plan:
 # Supporting terrain extends ~6km beyond each urban acquisition envelope.
 b=reg['bbox'];expanded=(b[0]-.09,b[1]-.055,b[2]+.09,b[3]+.055);codes={cities[i]['jurisdiction'] for i in reg['city_ids']};citybounds[reg['key']]=expanded
 for x in range(math.floor(expanded[0]*8),math.ceil(expanded[2]*8)):
  for y in range(math.floor(expanded[1]*8),math.ceil(expanded[3]*8)):
   if (x,y) in existing:continue
   tile=box(x/8,y/8,(x+1)/8,(y+1)/8)
   if 'QC' in codes and qc.intersects(tile):keys.setdefault((x,y),{'datum':'CGVD28','regions':[]})['regions'].append(reg['key'])
   elif usa.intersects(tile):keys.setdefault((x,y),{'datum':'NAVD88','regions':[]})['regions'].append(reg['key'])
# Complete the remaining CT/RI context so city approaches do not cross placeholder gaps.
for feature in json.loads((S/'six-state-boundaries.geojson').read_text(encoding='utf-8'))['features']:
 if feature['properties']['STUSAB'] not in ['CT','RI']:continue
 g=shape(feature['geometry']);x0,y0,x1,y1=g.bounds
 for x in range(math.floor(x0*8),math.ceil(x1*8)):
  for y in range(math.floor(y0*8),math.ceil(y1*8)):
   if (x,y) not in existing and g.intersects(box(x/8,y/8,(x+1)/8,(y+1)/8)):keys.setdefault((x,y),{'datum':'NAVD88','regions':[]})
print('CITY_GROUND_PLAN',len(keys),'tiles','Canadian',sum(x['datum']=='CGVD28' for x in keys.values()),flush=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,d):p.write_text(json.dumps(d,indent=2,allow_nan=False),encoding='utf-8')
# A cached source crop retains the original CDEM EPSG3979 grid and CGVD28 meters.
CDEM='https://datacube-prod-data-public.s3.ca-central-1.amazonaws.com/store/elevation/cdem-cdsm/cdem/cdem-canada-dem.tif'
qc_regions=sorted({reg for info in keys.values() if info['datum']=='CGVD28' for reg in info['regions']})
def get_cdem(reg):
 p=S/'ground-sources'/(reg+'-cdem.tif');meta=p.with_suffix('.source.json')
 if p.exists() and meta.exists():return reg,p
 b=citybounds[reg];# Snap the crop outwards enough to cover full runtime tiles, plus interpolation halo.
 b=(math.floor(b[0]*8)/8-.002,math.floor(b[1]*8)/8-.002,math.ceil(b[2]*8)/8+.002,math.ceil(b[3]*8)/8+.002)
 for attempt in range(4):
  try:
   with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT=90,GDAL_CACHEMAX=128):
    with rasterio.open('/vsicurl/'+CDEM) as ds:
     bounds=transform_bounds(4326,ds.crs,*b,densify_pts=21);w=from_bounds(*bounds,ds.transform).round_offsets().round_lengths();a=ds.read(1,window=w);profile={'driver':'GTiff','height':a.shape[0],'width':a.shape[1],'count':1,'dtype':a.dtype,'crs':ds.crs,'transform':ds.window_transform(w),'nodata':ds.nodata,'compress':'deflate','tiled':True}
     with rasterio.open(p.with_suffix('.partial.tif'),'w',**profile) as out:out.write(a,1)
   p.with_suffix('.partial.tif').replace(p);dump(meta,{'url':CDEM,'crop_bounds_requested':b,'source_crs':'EPSG3979','source_pixel_m':16,'vertical_datum':'CGVD28; no NAVD88 relabel/conversion','source_period':'CDEM1945-2011','sha256':sha(p),'license':'Open Government Licence Canada https://open.canada.ca/en/open-government-licence-canada'});return reg,p
  except Exception:
   if attempt==3:raise
   time.sleep(2**attempt)
sources={}
with cf.ThreadPoolExecutor(max_workers=2) as pool:
 for f in cf.as_completed([pool.submit(get_cdem,k) for k in qc_regions]):
  k,p=f.result();sources[k]=p;print('CDEM_CROP',len(sources),'/',len(qc_regions),k,flush=True)
# USGS original 1-degree source files, reusing the existing verified four-state cache.
spec=importlib.util.spec_from_file_location('city_usgs',R/'Tools/prepare_northeast_elevation.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
uskeys=sorted({(math.floor(k[0]/8),math.floor(k[1]/8)) for k,v in keys.items() if v['datum']=='NAVD88'});us={}
def get_usgs(k):
 x,y=k;name=f'n{y+1:02d}w{abs(x):03d}';p=R/'SourceAssets/Northeast/usgs-1arcsecond'/f'USGS_1_{name}.tif';mod.download(f'{mod.BASE}/{name}/USGS_1_{name}.tif',p);return k,p
with cf.ThreadPoolExecutor(max_workers=2) as pool:
 for f in cf.as_completed([pool.submit(get_usgs,k) for k in uskeys]):
  k,p=f.result();us[k]=p;print('CITY_USGS',k,flush=True)
rows=[]
def build(item):
 (x,y),v=item;name=f'{x}_{y}';p=O/'elevation'/f'{name}.f32';m=p.with_suffix('.json');p.parent.mkdir(exist_ok=True)
 source=sources[v['regions'][0]] if v['datum']=='CGVD28' else us[(math.floor(x/8),math.floor(y/8))]
 if p.exists() and m.exists():
  cached=json.loads(m.read_text(encoding='utf-8'));mp=O/cached['landmask_file']
  if mp.exists():cached['landmask_sha256']=sha(mp)
  return cached
 a=np.full((451,451),np.nan,dtype=np.float32)
 with rasterio.open(source) as ds:reproject(rasterio.band(ds,1),a,src_transform=ds.transform,src_crs=ds.crs,src_nodata=ds.nodata,dst_transform=from_origin(x/8-1/7200,(y+1)/8+1/7200,1/3600,1/3600),dst_crs=4326,dst_nodata=np.nan,resampling=Resampling.bilinear,num_threads=1)
 a=np.flipud(a).copy();a[(a<-100)|(a>3000)|(~np.isfinite(a))]=np.nan;p.write_bytes(a.astype('<f4').tobytes());mask=np.isfinite(a).astype(np.uint8);maskdir=O/'landmask';maskdir.mkdir(exist_ok=True);mp=maskdir/f'{name}.u8';mp.write_bytes(mask.tobytes());valid=np.isfinite(a)
 row={'key':[x,y],'file':f'elevation/{name}.f32','landmask_file':f'landmask/{name}.u8','grid':451,'vertical_datum':v['datum'],'display_datum_note':'Canadian CGVD28 source retained as approximate orthometric MSL; not fully harmonized to US NAVD88' if v['datum']=='CGVD28' else 'USGS NAVD88 source meters','source_file':str(source.relative_to(R)),'sha256':sha(p),'landmask_sha256':sha(mp),'valid_samples':int(valid.sum()),'nodata_samples':int((~valid).sum()),'min_m':float(a[valid].min()) if valid.any() else None,'max_m':float(a[valid].max()) if valid.any() else None};dump(m,row);return row
with cf.ThreadPoolExecutor(max_workers=3) as pool:
 for f in cf.as_completed([pool.submit(build,k) for k in sorted(keys.items())]):
  rows.append(f.result())
  if len(rows)%25==0:print('CITY_GROUND_TILES',len(rows),'/',len(keys),flush=True)
dump(O/'index.json',{'schema':1,'grid':451,'complete_acquisition':len(rows)==len(keys),'scope':'CT/RI context terrain plus city urban envelopes and support buffers; not full Quebec province terrain','height_policy':'US NAVD88 and Canadian CGVD28 explicit per tile; approximate common orthometric display, full vertical-datum harmonization pending','tiles':sorted(rows,key=lambda x:x['key'])});print('CITY_GROUND_COMPLETE',len(rows),flush=True)
