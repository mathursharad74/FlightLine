from pathlib import Path
import json,sys,math
r=Path(__file__).resolve().parents[1];sys.path.insert(0,str(r/'Tools/CityPython'));import rasterio
from rasterio.warp import transform
j=json.loads((r/'SceneryRuntime/RegionalCities/Ground/index.json').read_text(encoding='utf-8'));m={tuple(x['key']):x for x in j['tiles']}
for a in [json.loads(x) for x in (r/'SourceAssets/RegionalTowns/Shards/towns-qc--62_46/ground-gaps.jsonl').read_text(encoding='utf-8').splitlines()]:
 lon,lat=a['lon'],a['lat'];q=m[(math.floor(lon*8),math.floor(lat*8))];p=r/q['source_file']
 with rasterio.open(p) as ds:
  x,y=transform(4326,ds.crs,[lon],[lat]);row,col=ds.index(x[0],y[0]);patch=ds.read(1,window=rasterio.windows.Window(col-10,row-10,21,21));samples=[]
  for yy in range(21):
   for xx in range(21):
    v=float(patch[yy,xx]);sx,sy=ds.xy(row-10+yy,col-10+xx);dist=math.hypot(sx-x[0],sy-y[0])
    if v!=ds.nodata:samples.append((dist,v))
  print(a['id'],sorted(samples)[:6])
