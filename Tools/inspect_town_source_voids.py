from pathlib import Path
import json,sys,math
r=Path(__file__).resolve().parents[1];sys.path.insert(0,str(r/'Tools/CityPython'));import numpy as np,rasterio
from rasterio.warp import transform
for name in ['towns-qc--70_46']:
 a=json.loads((r/'SceneryRuntime/RegionalCities/Ground/index.json').read_text(encoding='utf-8'));m={tuple(x['key']):x for x in a['tiles']}
 for line in (r/'SourceAssets/RegionalTowns/Shards'/name/'ground-gaps.jsonl').read_text(encoding='utf-8').splitlines()[::8]:
  p=json.loads(line);lon,lat=p['lon'],p['lat'];k=(math.floor(lon*8),math.floor(lat*8));q=m[k];grid=np.fromfile(r/'SceneryRuntime/RegionalCities/Ground'/q['file'],dtype='<f4').reshape(451,451);x=int((lon-k[0]/8)*3600);y=int((lat-k[1]/8)*3600);src=r/q['source_file']
  with rasterio.open(src) as ds:
   xx,yy=transform(4326,ds.crs,[lon],[lat]);rr,cc=ds.index(xx[0],yy[0]);patch=ds.read(1,window=rasterio.windows.Window(cc-2,rr-2,5,5));print(k,q['source_file'],ds.nodata,'raw',patch.tolist(),'native',grid[y:y+2,x:x+2].tolist())
