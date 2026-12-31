"""Offline classified summer color derivatives; original imagery stays immutable."""
from pathlib import Path
import sys,json,hashlib,functools
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'Tools/CityPython'))
import numpy as np
from PIL import Image,ImageFilter
O=R/'SceneryRuntime/SeasonalTerrain';O.mkdir(exist_ok=True);V=R/'SceneryRuntime/Massachusetts/vectors';index=json.loads((V/'landcover-index.json').read_text());tiles={tuple(t['tile']):t for t in index['tiles']};origin=json.loads((R.parent/'flightline/boston-data.json').read_text())['origin']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
@functools.lru_cache(maxsize=12)
def cover(tx,ty):
 t=tiles.get((tx,ty));return np.frombuffer((V/t['file']).read_bytes(),dtype=np.uint8).reshape(512,512) if t else np.zeros((512,512),dtype=np.uint8)
rows=[];counts={};excluded=0
for p in sorted((R/'SceneryRuntime/Northeast/imagery').glob('*.png')):
 x,y=map(int,p.stem.split('_'));a=np.asarray(Image.open(p).convert('RGB'));h,w=a.shape[:2]
 lon=x/8+(np.arange(w)+.5)*.125/w;lat=(y+1)/8-(np.arange(h)+.5)*.125/h
 east=(lon-origin['lon'])*82300;north=(lat-origin['lat'])*111320-800
 tx=np.floor(east/10000).astype(int);ty=np.floor(north/10000).astype(int);col=np.clip(np.floor((east/10000-tx)*512).astype(int),0,511);row=np.clip(np.floor((1-(north/10000-ty))*512).astype(int),0,511);c=np.zeros((h,w),dtype=np.uint8)
 for xx in np.unique(tx):
  cols=np.where(tx==xx)[0]
  for yy in np.unique(ty):
   rr=np.where(ty==yy)[0];c[np.ix_(rr,cols)]=cover(int(xx),int(yy))[np.ix_(row[rr],col[cols])]
 allowed=np.isin(c,[5,7,8,9,10,12]);forest=np.isin(c,[9,10,12]);strength=np.asarray(Image.fromarray((allowed*255).astype('uint8')).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1)),dtype=np.float32)/255;strength*=allowed
 # Linear-light hue replacement with retained source luminance/detail, not a green image overlay.
 rgb=a.astype(np.float32)/255;rgb=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4);luma=rgb@np.array([.2126,.7152,.0722],dtype=np.float32)
 palette=np.where(forest[:,:,None],np.array([.042,.102,.031]),np.array([.095,.19,.048]));target=palette/(palette@np.array([.2126,.7152,.0722]))[:,:,None]*luma[:,:,None]*np.where(forest,.85,.98)[:,:,None]
 out=rgb*(1-strength[:,:,None])+target*strength[:,:,None];out=np.clip(out,0,1);out=np.where(out<=.0031308,out*12.92,1.055*out**(1/2.4)-.055);out=np.clip(np.rint(out*255),0,255).astype('uint8');out[~allowed]=a[~allowed]
 assert np.array_equal(out[~allowed],a[~allowed]);changed=np.any(out!=a,axis=2);n=int(changed.sum());excluded+=int((~allowed).sum())
 if not n:continue
 dest=O/'imagery'/p.name;dest.parent.mkdir(exist_ok=True);Image.fromarray(out).save(dest)
 rows.append(dict(file='imagery/'+p.name,target='SceneryRuntime/Northeast/imagery/'+p.name,source_sha256=sha(p),sha256=sha(dest),changed_pixels=n,unchanged_excluded_pixels=int((~allowed).sum())))
 for code in [5,7,8,9,10,12]:counts[str(code)]=counts.get(str(code),0)+int(((c==code)&changed).sum())
 if len(rows)%40==0:print('SUMMER_TILES',len(rows),flush=True)
j=dict(complete=True,season='summer artistic reconstruction from classified historical imagery',source_landcover='MassGIS2016',landcover_index_sha256=sha(V/'landcover-index.json'),source_unchanged=True,classes=[5,7,8,9,10,12],excluded_pixels_byte_identical=excluded,changed_pixels_by_class=counts,tiles=rows,limits='Massachusetts classified coverage only; historic imagery with source-guided summer colors, not a new aerial survey. Unknown/impervious/shore/bare/water/marsh/cultivated pixels unchanged.')
(O/'index.json').write_text(json.dumps(j,indent=2)+'\n',encoding='utf-8');print('SUMMER_READY',len(rows),counts,flush=True)
