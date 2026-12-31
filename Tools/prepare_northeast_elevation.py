"""Public-domain USGS 3DEP four-state source acquisition and native-grid offline pack.
Resume verified files; no shader imagery or zero-height substitution for source nodata.
"""
from pathlib import Path
import concurrent.futures as cf,hashlib,json,math,time,urllib.request,urllib.parse
import numpy as np,rasterio
from rasterio.warp import reproject,Resampling
from rasterio.transform import from_origin
from shapely.geometry import shape,box,mapping
ROOT=Path(__file__).resolve().parents[1];SRC=ROOT/'SourceAssets/Northeast';OUT=ROOT/'SceneryRuntime/Northeast';SRC.mkdir(parents=True,exist_ok=True);OUT.mkdir(parents=True,exist_ok=True)
STATES={'25':'MA','50':'VT','33':'NH','36':'NY'};STEP=1/3600;GRID=451
BASE='https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/1/TIFF/current'
def write(p,obj):
 p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix(p.suffix+'.tmp');tmp.write_text(json.dumps(obj,indent=2,allow_nan=False));tmp.replace(p)
def download(url,p):
 meta=p.with_suffix(p.suffix+'.source.json')
 if p.exists() and meta.exists():
  row=json.loads(meta.read_text())
  if p.stat().st_size==row['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256']:return row
 for attempt in range(4):
  try:
   req=urllib.request.Request(url,headers={'User-Agent':'Flightline-offline-geographic-terrain/1.0'})
   with urllib.request.urlopen(req,timeout=120) as response:
    tmp=p.with_suffix(p.suffix+'.part');p.parent.mkdir(parents=True,exist_ok=True)
    with tmp.open('wb') as f:
     while b:=response.read(1024*1024):f.write(b)
    headers=dict(response.headers)
   expected=int(headers.get('Content-Length',tmp.stat().st_size))
   if tmp.stat().st_size!=expected:raise ValueError('Truncated source')
   tmp.replace(p);row={'url':url,'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'last_modified':headers.get('Last-Modified'),'etag':headers.get('ETag'),'acquired_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())};write(meta,row);return row
  except Exception:
   if attempt==3:raise
   time.sleep(2**attempt)
def main():
 query={'where':"STATE IN ('25','50','33','36')",'outFields':'STATE,STUSAB,NAME,AREALAND,AREAWATER','outSR':4326,'returnGeometry':'true','f':'geojson','maxAllowableOffset':0.00005}
 bp=SRC/'census-2026-states.geojson';download('https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/State_County/MapServer/0/query?'+urllib.parse.urlencode(query),bp)
 raw=json.loads(bp.read_text());states={f['properties']['STUSAB']:shape(f['geometry']) for f in raw['features']}
 if set(states)!=set(STATES.values()):raise ValueError('Wrong boundary scope')
 write(OUT/'boundaries.json',{'source':'Census TIGERweb January1 2026 states; geometry simplified5e-5degree by service; includes legal waters','sha256':hashlib.sha256(bp.read_bytes()).hexdigest(),'features':raw['features']})
 degree={};tiles={}
 for state,geom in states.items():
  x0,y0,x1,y1=geom.bounds
  for x in range(math.floor(x0),math.ceil(x1)):
   for y in range(math.floor(y0),math.ceil(y1)):
    if geom.intersection(box(x,y,x+1,y+1)).area>1e-10:degree.setdefault((x,y),[]).append(state)
  for x in range(math.floor(x0*8),math.ceil(x1*8)):
   for y in range(math.floor(y0*8),math.ceil(y1*8)):
    if geom.intersection(box(x/8,y/8,(x+1)/8,(y+1)/8)).area>1e-10:tiles.setdefault((x,y),[]).append(state)
 write(SRC/'acquisition-plan.json',{'states':list(states),'sources':len(degree),'tiles':len(tiles),'estimated_runtime_bytes':len(tiles)*GRID*GRID*4,'vertical_datum':'NAVD88 orthometric meters','source_resolution':'1arcsecond; ~23–31m in region','sources_keys':[list(k) for k in sorted(degree)]})
 print(f'{len(degree)} USGS source rasters; {len(tiles)} geographic runtime tiles',flush=True)
 def acquire(key):
  x,y=key;name=f'n{y+1:02d}w{abs(x):03d}';p=SRC/'usgs-1arcsecond'/f'USGS_1_{name}.tif'
  try:row=download(f'{BASE}/{name}/USGS_1_{name}.tif',p)
  except urllib.error.HTTPError as exc:
   if exc.code==404:return key,(None,{'status':'USGS has no1arcsecond raster for this legal-state-boundary cell; source unavailable, NOT zero terrain','cell':list(key),'states':degree[key],'sha256':hashlib.sha256(str(key).encode()).hexdigest()})
   raise
  with rasterio.open(p) as ds:
   if ds.count!=1 or not ds.crs:raise ValueError('Invalid elevation raster')
   row.update(crs=str(ds.crs),bounds=list(ds.bounds),shape=[ds.height,ds.width],nodata=ds.nodata,resolution=list(ds.res),states=degree[key]);write(p.with_suffix('.metadata.json'),row)
  return key,(p,row)
 sources={};errors=[]
 with cf.ThreadPoolExecutor(max_workers=4) as pool:
  for f in cf.as_completed([pool.submit(acquire,k) for k in sorted(degree)]):
   try:k,v=f.result();sources[k]=v;print(f'Source {len(sources)}/{len(degree)} {k}',flush=True)
   except Exception as e:errors.append(str(e));print('SOURCE_ERROR '+str(e),flush=True)
 write(SRC/'source-inventory.json',{'sources':[v[1] for v in sources.values()],'errors':errors})
 if errors:raise RuntimeError(f'{len(errors)} source files unavailable; pack not activated')
 rows=[]
 def build(item):
  (x,y),codes=item;k=(math.floor(x/8),math.floor(y/8));p,source=sources[k];name=f'{x}_{y}';target=OUT/'elevation'/f'{name}.f32';metadata=target.with_suffix('.json')
  if target.exists() and metadata.exists():
   row=json.loads(metadata.read_text());raw=target.read_bytes()
   if row.get('source_sha256')==source['sha256'] and len(raw)==GRID*GRID*4 and hashlib.sha256(raw).hexdigest()==row['sha256']:return row
  a=np.full((GRID,GRID),np.nan,dtype=np.float32)
  if p is not None:
   with rasterio.open(p) as ds:
    reproject(rasterio.band(ds,1),a,src_transform=ds.transform,src_crs=ds.crs,src_nodata=ds.nodata,dst_transform=from_origin(x/8-STEP/2,(y+1)/8+STEP/2,STEP,STEP),dst_crs='EPSG:4326',dst_nodata=np.nan,resampling=Resampling.bilinear,num_threads=1,init_dest_nodata=True)
  a=np.flipud(a).copy();a[(a<-100)|(a>2500)|(~np.isfinite(a))]=np.nan;valid=np.isfinite(a);raw=a.astype('<f4').tobytes();target.parent.mkdir(parents=True,exist_ok=True);tmp=target.with_suffix('.tmp');tmp.write_bytes(raw);tmp.replace(target)
  row={'key':[x,y],'bounds_deg':[x/8,y/8,(x+1)/8,(y+1)/8],'states':codes,'file':f'elevation/{name}.f32','grid':GRID,'sha256':hashlib.sha256(raw).hexdigest(),'source_sha256':source['sha256'],'source_file':p.name if p is not None else None,'valid_samples':int(valid.sum()),'nodata_samples':int((~valid).sum()),'min_m':float(a[valid].min()) if valid.any() else None,'max_m':float(a[valid].max()) if valid.any() else None};write(metadata,row);return row
 with cf.ThreadPoolExecutor(max_workers=4) as pool:
  for f in cf.as_completed([pool.submit(build,item) for item in tiles.items()]):
   rows.append(f.result())
   if len(rows)%50==0:print(f'Built {len(rows)}/{len(tiles)}',flush=True)
 manifest={'schema':1,'pack_id':'USGS3DEP-MA-VT-NH-NY-20261215','states':list(states),'horizontal_crs':'WGS84 EPSG4326 resampled from recorded source CRS; datum transformation uncertainty retained','vertical_datum':'NAVD88 orthometric meters; no ellipsoid-height conversion applied','native_resolution':'1arcsecond USGS3DEP; ~23–31m; source-dependent vertical accuracy, not survey truth','grid':GRID,'tile_degrees':.125,'source_step_degrees':STEP,'binary':'little-endian float32 south-to-north rows west-to-east columns; NaN means unavailable','source':'USGS3DEP public-domain bare earth; Census2026 state legal polygons','source_rasters':sum(p is not None for p,row in sources.values()),'unavailable_source_cells':[list(k) for k,(p,row) in sources.items() if p is None],'full_land_coverage_verified':False,'expected_tiles':len(tiles),'complete_acquisition':True,'nodata_policy':'Source NaN preserved; coastal/legal-water nodata not relabeled as measured land or zero elevation','per_state':{s:{'tiles':sum(s in r['states'] for r in rows),'valid_samples':sum(r['valid_samples'] for r in rows if s in r['states']),'nodata_samples':sum(r['nodata_samples'] for r in rows if s in r['states'])} for s in states},'tiles':sorted(rows,key=lambda r:r['key'])}
 write(OUT/'index.json',manifest);print('REGIONAL_PACK_ACQUIRED '+json.dumps(manifest['per_state']),flush=True)
if __name__=='__main__':main()
