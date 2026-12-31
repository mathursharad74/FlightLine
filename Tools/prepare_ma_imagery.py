"""Resumable credited MassGIS 2023 offline ortho textures, not map screenshots.

Downloads public XYZ cache tiles, mosaics them in EPSG3857 and reprojects pixel
centers into the inherited simulator's east/north tile bounds. Four workers.
"""
import argparse,concurrent.futures,hashlib,io,json,math,threading,time,urllib.request,urllib.error
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'SourceAssets/Massachusetts/imagery'
DEM=ROOT/'SourceAssets/Massachusetts/elevation/index.json'
SOURCE='https://tiles.arcgis.com/tiles/hGdibHYSPO59RG1h/arcgis/rest/services/orthos2023/MapServer'
ITEM='https://www.arcgis.com/sharing/rest/content/items/6c7009c789354573a42af7251fb768a4?f=json'
ORIGIN={'lat':42.35105816666667,'lon':-71.01179388888889}
RADIUS=6378137.;TILE=10000
LOCKS={};MASTER=threading.Lock()

def write(path,value):
 path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_suffix(path.suffix+'.tmp')
 tmp.write_text(json.dumps(value,indent=2),encoding='utf8');tmp.replace(path)
def fetch(url):
 for attempt in range(5):
  try:
   with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Flightline-MassGIS-offline-ortho/1.0'}),timeout=60) as response:return response.read()
  except urllib.error.HTTPError as error:
   if error.code==404:return None
   if attempt==4:raise
  except Exception:
   if attempt==4:raise
  time.sleep(2**attempt)
def ll(x,y):return x/82300+ORIGIN['lon'],(y+800)/111320+ORIGIN['lat']
def merc(lon,lat):return RADIUS*math.radians(lon),RADIUS*math.log(math.tan(math.pi/4+math.radians(lat)/2))
def profile(tile):
 if tile[0] in (-1,0) and tile[1] in (-1,0):return 4096,16
 if abs(tile[0])<=1 and abs(tile[1])<=1:return 2048,15
 return 1024,14
def xyz(z,x,y):
 name=f'{z}/{x}/{y}';path=OUT/'xyz-cache'/f'{name}.bin';missing=path.with_suffix('.404')
 with MASTER:lock=LOCKS.setdefault(name,threading.Lock())
 with lock:
  if missing.exists():return None
  if path.exists():
   try:
    image=Image.open(io.BytesIO(path.read_bytes())).convert('RGBA')
    if image.size==(256,256):return image
   except Exception:pass
  body=fetch(f'{SOURCE}/tile/{z}/{y}/{x}')
  if body is None:
   missing.parent.mkdir(parents=True,exist_ok=True);missing.write_text('HTTP404: source imagery unavailable',encoding='utf8');return None
  image=Image.open(io.BytesIO(body)).convert('RGBA')
  if image.size!=(256,256):raise ValueError(f'Unexpected XYZ dimensions {name}: {image.size}')
  path.parent.mkdir(parents=True,exist_ok=True);temp=path.with_suffix('.tmp');temp.write_bytes(body);temp.replace(path)
  return image

def assemble(tile,service):
 size,z=profile(tile);name=f'{tile[0]}_{tile[1]}';jpg=OUT/'tiles'/f'{name}.jpg';meta=jpg.with_suffix('.json')
 if jpg.exists() and meta.exists():
  row=json.loads(meta.read_text());body=jpg.read_bytes()
  if row.get('texture_size')==size and row.get('sourcezoom')==z and hashlib.sha256(body).hexdigest()==row['sha256']:
   if Image.open(io.BytesIO(body)).size==(size,size):return row
 info=service['tileInfo'];res=next(l['resolution'] for l in info['lods'] if l['level']==z)
 origin=info['origin'];x0,y0=tile[0]*TILE,tile[1]*TILE
 lon0,lat0=ll(x0,y0);lon1,lat1=ll(x0+TILE,y0+TILE)
 mx0,my0=merc(lon0,lat0);mx1,my1=merc(lon1,lat1)
 # One-pixel interpolation border; these are service XYZ pixel bounds, not geo degrees.
 px0=(mx0-origin['x'])/res;px1=(mx1-origin['x'])/res
 py0=(origin['y']-my1)/res;py1=(origin['y']-my0)/res
 tx0,tx1=math.floor((px0-1)/256),math.floor((px1+1)/256)
 ty0,ty1=math.floor((py0-1)/256),math.floor((py1+1)/256)
 mosaic=Image.new('RGBA',((tx1-tx0+1)*256,(ty1-ty0+1)*256),(0,0,0,0));missing=[]
 for ty in range(ty0,ty1+1):
  for tx in range(tx0,tx1+1):
   image=xyz(z,tx,ty)
   if image is None:missing.append([z,tx,ty])
   else:mosaic.paste(image,((tx-tx0)*256,(ty-ty0)*256))
 source=np.asarray(mosaic);output=np.zeros((size,size,3),dtype=np.uint8);coverage=np.zeros((size,size),dtype=np.uint8)
 # Pixel-center sampling: geographic longitude is linear across columns, latitude
 # linear north-to-south across rows, transformed independently into Mercator.
 longitude=(x0+(np.arange(size)+.5)*TILE/size)/82300+ORIGIN['lon']
 gx=(RADIUS*np.radians(longitude)-origin['x'])/res-tx0*256-.5
 ix=np.floor(gx).astype(int);fx=(gx-ix).astype(np.float32)
 for first in range(0,size,128):
  end=min(size,first+128)
  latitude=(y0+TILE-(np.arange(first,end)+.5)*TILE/size+800)/111320+ORIGIN['lat']
  my=RADIUS*np.log(np.tan(np.pi/4+np.radians(latitude)/2))
  gy=(origin['y']-my)/res-ty0*256-.5;iy=np.floor(gy).astype(int);fy=(gy-iy).astype(np.float32)
  a=source[iy[:,None],ix[None,:]].astype(np.float32);b=source[iy[:,None],ix[None,:]+1].astype(np.float32)
  c=source[iy[:,None]+1,ix[None,:]].astype(np.float32);d=source[iy[:,None]+1,ix[None,:]+1].astype(np.float32)
  weights=fx[None,:,None];vertical=fy[:,None,None]
  rgba=((1-vertical)*((1-weights)*a+weights*b)+vertical*((1-weights)*c+weights*d))
  output[first:end]=np.rint(rgba[:,:,:3]).clip(0,255).astype(np.uint8)
  coverage[first:end]=np.where(rgba[:,:,3]>=254,255,0).astype(np.uint8)
 jpg.parent.mkdir(parents=True,exist_ok=True);temp=jpg.with_suffix('.tmp')
 Image.fromarray(output).save(temp,format='JPEG',quality=88,optimize=True);temp.replace(jpg)
 mask=jpg.with_suffix('.coverage.png');Image.fromarray(coverage).save(mask)
 row={'tile':list(tile),'file':f'tiles/{name}.jpg','bounds_m':[x0,y0,x0+TILE,y0+TILE],
  'texture_size':size,'output_pixel_spacing_m':TILE/size,'sourcezoom':z,
  'source_webmercator_m_per_pixel':res,'approx_source_ground_m_per_pixel_at_center':res*math.cos(math.radians((lat0+lat1)/2)),
  'sha256':hashlib.sha256(jpg.read_bytes()).hexdigest(),'bytes':jpg.stat().st_size,
  'coverage_file':f'tiles/{name}.coverage.png','coverage_fraction':float(np.count_nonzero(coverage)/coverage.size),
  'missing_xyz_tiles':missing,'source_xyz_bounds':[tx0,ty0,tx1,ty1],'geographic_bounds_wgs84':[lon0,lat0,lon1,lat1]}
 write(meta,row);return row

def manifest(rows,tiles,failures):
 write(OUT/'index.json',{'version':1,'source':SOURCE,'source_item':ITEM,'source_year':2023,
  'credit':'MassGIS (Bureau of Geographic Information), Commonwealth of Massachusetts EOTSS; source2023funding MassDOT,State911,EOTSS',
  'origin':ORIGIN,'tile_size_m':TILE,'orientation':'North at image top; imageU west-to-east; imageV north-to-south; pixelcenters lie half outputpixel insidebounds',
  'horizontal_coordinates':'Legacy simulator x=(lon-origin.lon)*82300; y=(lat-origin.lat)*111320-800. Geographic pixelcenter grid reprojected from EPSG3857 XYZ source.',
  'scope':'RealSpring2023 orthophotography resampled to9.765625m statebaseline,4.8828125m nearBoston,2.44140625m fourBoston/Logantiles; notnative15cm source or3Dphotogrammetry.',
  'requested_tiles':len(tiles),'downloaded_tiles':len(rows),'complete':len(rows)==len(tiles) and not failures,
  'failures':failures,'tiles':sorted(rows,key=lambda r:r['tile'])})

def validate():
 data=json.loads((OUT/'index.json').read_text());bad=[]
 for row in data['tiles']:
  path=OUT/row['file'];body=path.read_bytes()
  if hashlib.sha256(body).hexdigest()!=row['sha256'] or Image.open(io.BytesIO(body)).size!=(row['texture_size'],row['texture_size']):bad.append(row['tile'])
 # Independent geographic roundtrips and direction checks establish UV/geography contract.
 points=[('Logan',-71.009,42.364),('Greylock',-73.166,42.637),('Nantucket',-70.095,41.282)];checks=[]
 for name,lon,lat in points:
  east=(lon-ORIGIN['lon'])*82300;north=(lat-ORIGIN['lat'])*111320-800
  ix,iy=math.floor(east/TILE),math.floor(north/TILE)
  u=(east-ix*TILE)/TILE;v=1-(north-iy*TILE)/TILE
  backlon,backlat=ll(ix*TILE+u*TILE,iy*TILE+(1-v)*TILE)
  checks.append({'name':name,'tile':[ix,iy],'uv':[u,v],'inverse_error_deg':max(abs(lon-backlon),abs(lat-backlat)),
   'indexed':any(row['tile']==[ix,iy] for row in data['tiles'])})
 write(OUT/'validation.json',{'complete':data['complete'],'tiles':len(data['tiles']),'integrity_failures':bad,
  'total_output_bytes':sum(r['bytes'] for r in data['tiles']),'no_coverage_tiles':[r['tile'] for r in data['tiles'] if r['coverage_fraction']==0],
  'partial_coverage_tiles':sum(0<r['coverage_fraction']<1 for r in data['tiles']),
  'inverse_geographic_checks':checks,'scope':'Hashes/dimensions/coordinate roundtrip checks. Actual geographic alignment and sourcecontent need visualreview; transparent or404sourceareas remainunavailable,notinventedimagery.'})
 print(json.dumps({'tiles':len(data['tiles']),'complete':data['complete'],'bad':bad,'bytes':sum(r['bytes'] for r in data['tiles']),'checks':checks}),flush=True)
 if bad:raise RuntimeError('Imageryintegrityfailures')

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--validate-only',action='store_true');parser.add_argument('--limit',type=int);args=parser.parse_args()
 OUT.mkdir(parents=True,exist_ok=True)
 if args.validate_only:return validate()
 service=json.loads(fetch(SOURCE+'?f=json'));write(OUT/'service-metadata.json',service);write(OUT/'item-metadata.json',json.loads(fetch(ITEM)))
 tiles=[tuple(row['tile']) for row in json.loads(DEM.read_text())['tiles']];tiles.sort(key=lambda t:t[0]*t[0]+t[1]*t[1])
 if args.limit:tiles=tiles[:args.limit]
 rows=[];failures=[];manifest(rows,tiles,failures)
 print(f'Starting{len(tiles)} realortho tiles, fourworkers, baselinez14/1024,Bostonz15/2048/corez16/4096',flush=True)
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
  futures={pool.submit(assemble,t,service):t for t in tiles}
  for future in concurrent.futures.as_completed(futures):
   tile=futures[future]
   try:rows.append(future.result())
   except Exception as error:failures.append({'tile':list(tile),'error':str(error)})
   manifest(rows,tiles,failures);print(f'{len(rows)}/{len(tiles)} imagerytilescomplete,{len(failures)}failures,last{tile}',flush=True)
 validate()
 if failures:raise SystemExit(f'{len(failures)} failed; cachedXYZandhashedoutputsretainedforresume')
if __name__=='__main__':main()
