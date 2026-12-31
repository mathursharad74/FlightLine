"""Resumable offline MassGIS DEM extraction; raw values, never shaded-relief colors.

Use the bundled Python (numpy/Pillow). Run without flags to fetch all municipal
ring bounding-box / road tiles, or --validate-only after a completed download.
"""
import argparse, concurrent.futures, hashlib, io, json, math, time, urllib.parse, urllib.request
from pathlib import Path
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'SourceAssets/Massachusetts/elevation'
VECTORS=ROOT/'SourceAssets/Massachusetts/vectors'
SOURCE='https://arcgisserver.digital.mass.gov/arcgisserver/rest/services/LiDAR/ELEVATION_LIDAR_INT_2013to2021/ImageServer'
ITEM='https://www.arcgis.com/sharing/rest/content/items/8bba74ddf38e4254aa08b83847e2501d'
ORIGIN={'lat':42.35105816666667,'lon':-71.01179388888889}
TILE=10000; GRID=257; STEP=TILE/(GRID-1)

def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(path.suffix+'.tmp')
    temp.write_text(json.dumps(data,indent=2,allow_nan=False),encoding='utf-8');temp.replace(path)

def fetch(url,params=None,binary=False):
    if params: url+='?'+urllib.parse.urlencode(params)
    for attempt in range(5):
        try:
            req=urllib.request.Request(url,headers={'User-Agent':'Flightline-offline-MassGIS-scenery/1.0'})
            with urllib.request.urlopen(req,timeout=100) as response: body=response.read()
            if binary:return body
            data=json.loads(body)
            if 'error' in data:raise RuntimeError(str(data['error']))
            return data
        except Exception:
            if attempt==4:raise
            time.sleep(2**attempt)

def ll(x,y):return [x/82300+ORIGIN['lon'],(y+800)/111320+ORIGIN['lat']]
def xy(lon,lat):return [(lon-ORIGIN['lon'])*82300,(lat-ORIGIN['lat'])*111320-800]
def key(tile):return f'{tile[0]}_{tile[1]}'

def decode_tiff(body):
    image=Image.open(io.BytesIO(body));tags=image.tag_v2
    # ArcGIS writes valid sparse uncompressed float TIFFs with tile offset/count=0
    # where DEM has no coverage (ocean / outside state). Pillow calls these truncated.
    # Decode the tiled layout explicitly, preserving sparse blocks as NaN.
    if tags.get(259)==1 and tags.get(258)==(32,) and tags.get(339)==(3,) and 324 in tags:
        width,height=int(tags[256]),int(tags[257]);tw,th=int(tags[322]),int(tags[323])
        array=np.full((height,width),np.nan,dtype=np.float32)
        offsets,counts=tags[324],tags[325];cols=math.ceil(width/tw)
        if len(offsets)!=cols*math.ceil(height/th):raise ValueError('Wrong TIFF tile count')
        dtype='<f4' if body[:2]==b'II' else '>f4'
        for i,(offset,count) in enumerate(zip(offsets,counts)):
            if offset==0 and count==0:continue
            if count!=tw*th*4 or offset+count>len(body):raise ValueError('Truncated non-sparse TIFF block')
            block=np.frombuffer(body,dtype=dtype,count=tw*th,offset=offset).reshape(th,tw)
            x,y=(i%cols)*tw,(i//cols)*th;h,w=min(th,height-y),min(tw,width-x)
            array[y:y+h,x:x+w]=block[:h,:w]
        return array
    return np.asarray(image).astype(np.float32)

def enumerate_tiles():
    tiles=set()
    mask=json.loads((VECTORS/'municipal-land-mask.json').read_text())
    for town in mask['municipalities']:
        for ring in town['rings']:
            if not ring:continue
            xs=[p[0] for p in ring];ys=[p[1] for p in ring]
            for ix in range(math.floor(min(xs)/TILE),math.floor(max(xs)/TILE)+1):
                for iy in range(math.floor(min(ys)/TILE),math.floor(max(ys)/TILE)+1):tiles.add((ix,iy))
    roads=json.loads((VECTORS/'roads-index.json').read_text())
    tiles.update(tuple(row['tile']) for row in roads['tiles'])
    # Prioritize Boston and Logan first, but retain all mainland and island ring coverage.
    return sorted(tiles,key=lambda t:(t[0]**2+t[1]**2,t))

def download(tile):
    name=key(tile);path=OUT/'tiles'/f'{name}.f32';meta=OUT/'tiles'/f'{name}.json'
    if path.exists() and meta.exists():
        row=json.loads(meta.read_text());raw=path.read_bytes()
        if row.get('decoder_version')==2 and len(raw)==GRID*GRID*4 and hashlib.sha256(raw).hexdigest()==row.get('sha256'):return row
    x0,y0=tile[0]*TILE,tile[1]*TILE
    west,south=ll(x0-STEP/2,y0-STEP/2);east,north=ll(x0+TILE+STEP/2,y0+TILE+STEP/2)
    params={'f':'json','bbox':f'{west},{south},{east},{north}','bboxSR':4326,'imageSR':4326,
        'size':f'{GRID},{GRID}','format':'tiff','pixelType':'F32',
        'interpolation':'RSP_BilinearInterpolation','adjustAspectRatio':'false',
        'renderingRule':json.dumps({'rasterFunction':'None'})}
    response=fetch(SOURCE+'/exportImage',params)
    expected=[west,south,east,north];extent=response['extent']
    returned=[extent[k] for k in ['xmin','ymin','xmax','ymax']]
    if max(abs(a-b) for a,b in zip(expected,returned))>1e-9:raise ValueError(f'Extent changed: {name}')
    raw_tiff=fetch(response['href'],binary=True)
    array=decode_tiff(raw_tiff)
    if array.shape!=(GRID,GRID):raise ValueError(f'Unexpected TIFF shape {array.shape}: {name}')
    # TIFF source row zero is north; binary row zero is south for runtime mesh indexing.
    array=np.flipud(array).copy()
    # Official product range is -77 to 1065 m; outside a generous physical range
    # is NoData (typically -32768), not an ocean/floor elevation.
    invalid=(~np.isfinite(array))|(array<-100)|(array>1100)
    array[invalid]=np.nan
    finite=array[np.isfinite(array)]
    raw=array.astype('<f4').tobytes()
    path.parent.mkdir(parents=True,exist_ok=True)
    temporary=path.with_suffix('.tmp');temporary.write_bytes(raw);temporary.replace(path)
    row={'decoder_version':2,'tile':list(tile),'file':f'tiles/{name}.f32','bounds_m':[x0,y0,x0+TILE,y0+TILE],
        'grid_samples':GRID,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),
        'min_m':float(finite.min()) if finite.size else None,'max_m':float(finite.max()) if finite.size else None,
        'nodata_samples':int(invalid.sum()),'valid_samples':int(finite.size),
        'source_extent_wgs84':returned,'tiff_sha256':hashlib.sha256(raw_tiff).hexdigest(),
        'source':'MassGIS lidar integer DEM 2013–2021','source_quantization_m':1}
    write(meta,row);return row

def index(rows,tiles,errors):
    write(OUT/'index.json',{'version':1,'source':SOURCE,'credit':'MassGIS (Bureau of Geographic Information), Commonwealth of Massachusetts EOTSS',
        'origin':ORIGIN,'tile_size_m':TILE,'grid_samples':GRID,'sample_spacing_m':STEP,
        'binary':'IEEE754 little-endian float32; index = south_to_north_row*257 + west_to_east_column; NaN means unavailable',
        'horizontal_coordinates':'Legacy equirectangular simulator convention x=(lon-origin.lon)*82300; y=(lat-origin.lat)*111320-800. Not survey coordinates.',
        'vertical_units':'meters','vertical_datum':'NAVD88; underlying acquisitions use multiple geoid realizations; not a WGS84 ellipsoidal-height product',
        'source_quantization_m':1,'accuracy_limit':'Raw source is signed integer meters; resampled 39.0625 m mesh grid. Float samples do not imply submeter vertical accuracy. Fine terrain and runway profile require denser floating-point source data.',
        'requested_tiles':len(tiles),'downloaded_tiles':len(rows),'complete':len(rows)==len(tiles) and not errors,
        'failures':errors,'tiles':sorted(rows,key=lambda r:r['tile'])})

def sample(rows,x,y):
    tile=(math.floor(x/TILE),math.floor(y/TILE));row=rows.get(tile)
    if not row:return None
    a=np.fromfile(OUT/row['file'],dtype='<f4').reshape(GRID,GRID)
    u=(x-tile[0]*TILE)/STEP;v=(y-tile[1]*TILE)/STEP
    i=min(GRID-2,max(0,int(math.floor(u))));j=min(GRID-2,max(0,int(math.floor(v))))
    values=a[j:j+2,i:i+2]
    if not np.all(np.isfinite(values)):return None
    return float((1-v+j)*((1-u+i)*values[0,0]+(u-i)*values[0,1])+(v-j)*((1-u+i)*values[1,0]+(u-i)*values[1,1]))

def validate():
    manifest=json.loads((OUT/'index.json').read_text());rows={tuple(r['tile']):r for r in manifest['tiles']}
    integrity=[]
    for tile,row in rows.items():
        raw=(OUT/row['file']).read_bytes()
        if len(raw)!=GRID*GRID*4 or hashlib.sha256(raw).hexdigest()!=row['sha256']:
            integrity.append({'tile':list(tile),'error':'binary size/hash mismatch'})
    seams=[]
    for tile,row in sorted(rows.items()):
        a=np.fromfile(OUT/row['file'],dtype='<f4').reshape(GRID,GRID)
        for delta,axis in [((1,0),'east'),((0,1),'north')]:
            other=rows.get((tile[0]+delta[0],tile[1]+delta[1]))
            if not other:continue
            b=np.fromfile(OUT/other['file'],dtype='<f4').reshape(GRID,GRID)
            av,bv=(a[:,-1],b[:,0]) if axis=='east' else (a[-1,:],b[0,:])
            valid=np.isfinite(av)&np.isfinite(bv)
            diff=np.abs(av[valid]-bv[valid]);mismatch=int(np.count_nonzero(np.isfinite(av)!=np.isfinite(bv)))
            seams.append({'tile':list(tile),'neighbor':other['tile'],'axis':axis,'paired_valid_samples':int(valid.sum()),
                'nodata_mismatch_samples':mismatch,'max_abs_difference_m':float(diff.max()) if diff.size else None})
    sites=[('Logan',-71.009,42.364),('Boston',-71.065,42.355),('Wachusett',-71.887,42.489),
        ('Greylock',-73.166,42.637),('Springfield',-72.58,42.103),('Cape Cod',-70.30,41.70),
        ('Marthas Vineyard',-70.62,41.39),('Nantucket',-70.095,41.282)]
    holdouts=[]
    for name,lon,lat in sites:
        x,y=xy(lon,lat);ours=sample(rows,x,y)
        try:
            source=fetch(SOURCE+'/identify',{'f':'json','geometry':json.dumps({'x':lon,'y':lat,'spatialReference':{'wkid':4326}}),
                'geometryType':'esriGeometryPoint','returnGeometry':'false','returnCatalogItems':'false'})
            write(OUT/'validation'/f'identify-{name.replace(" ","-")}.json',source)
            value=float(source['value'])
            holdouts.append({'name':name,'lon':lon,'lat':lat,'runtime_interpolated_m':ours,'source_identify_m':value,
                'abs_difference_m':abs(ours-value) if ours is not None else None})
        except Exception as e:holdouts.append({'name':name,'error':str(e),'runtime_interpolated_m':ours})
    finite_seams=[r['max_abs_difference_m'] for r in seams if r['max_abs_difference_m'] is not None]
    write(OUT/'validation/report.json',{'complete_download':manifest['complete'],'tiles':len(rows),'integrity_failures':integrity,
        'seams_tested':len(seams),'max_seam_difference_m':max(finite_seams,default=None),'seams':seams,'holdouts':holdouts,
        'scope':'Independent source identify requests check units and position, not independent survey ground truth. Point-to-coarse-mesh differences are expected on slopes; no arbitrary rescaling to force agreement.'})
    print(json.dumps({'tiles':len(rows),'seams':len(seams),'max_seam_m':max(finite_seams,default=None),'holdouts':holdouts}),flush=True)
    if integrity:raise RuntimeError(f'{len(integrity)} binary integrity failures')

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--validate-only',action='store_true');parser.add_argument('--limit',type=int)
    args=parser.parse_args();OUT.mkdir(parents=True,exist_ok=True)
    if args.validate_only:return validate()
    write(OUT/'service-metadata.json',fetch(SOURCE,{'f':'json'}))
    write(OUT/'item-metadata.json',fetch(ITEM,{'f':'json'}))
    tiles=enumerate_tiles()
    if args.limit:tiles=tiles[:args.limit]
    rows=[];errors=[];index(rows,tiles,errors)
    print(f'Requested {len(tiles)} elevation tiles, 4 workers, {GRID} samples / {STEP} m spacing',flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futures={pool.submit(download,t):t for t in tiles}
        for future in concurrent.futures.as_completed(futures):
            tile=futures[future]
            try:rows.append(future.result())
            except Exception as e:errors.append({'tile':list(tile),'error':str(e)})
            index(rows,tiles,errors)
            print(f'{len(rows)}/{len(tiles)} complete, {len(errors)} failed; last {tile}',flush=True)
    validate()
    if errors:raise SystemExit(f'{len(errors)} tiles failed; rerun to retry (successful hashed tiles reused)')

if __name__=='__main__':main()
