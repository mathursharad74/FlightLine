from pathlib import Path
import json,math,hashlib
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[1];root=R/'SceneryRuntime/Northeast';rows=json.loads((root/'index.json').read_text())['tiles'];quality={}
def sampled(a,x,y,s):
 u=x/s;v=y/s;i=min(int(u),450//s-1);j=min(int(v),450//s-1);u-=i;v-=j;A=a[j*s,i*s];B=a[j*s,(i+1)*s];C=a[(j+1)*s,i*s];D=a[(j+1)*s,(i+1)*s]
 return float(A+(B-A)*u+(C-A)*v if u+v<=1 else D+(C-D)*(1-u)+(B-D)*(1-v))
for row in rows:
 if row['valid_samples']==0 or row['max_m']<300 or row['max_m']-row['min_m']<120:continue
 a=np.fromfile(root/row['file'],dtype='<f4').reshape(451,451);peaks=[]
 for y0,y1 in [(0,226),(225,451)]:
  for x0,x1 in [(0,226),(225,451)]:
   q=a[y0:y1,x0:x1]
   if np.isfinite(q).any():j,i=np.unravel_index(np.nanargmax(q),q.shape);peaks.append((int(i+x0),int(j+y0),float(q[j,i])))
 errors={}
 for s in [1,3,9,25,75]:
  losses=[max(0,h-sampled(a,x,y,s)) for x,y,h in peaks];errors[str(s)]=round(max((v for v in losses if math.isfinite(v)),default=0),3)
 quality[f"{row['key'][0]}_{row['key'][1]}"]={'peak_error_m':errors,'critical_native_samples':peaks}
d={'schema':1,'method':'Four authoritative native-grid quadrant maxima per high-relief tile; source heights unchanged, coarsening constrained by visible peak loss','tiles':quality};(root/'terrain-quality.json').write_text(json.dumps(d,separators=(',',':')),encoding='utf-8');print('PEAK_QUALITY_TILES',len(quality),flush=True)
folder=R/'SourceAssets/SurfaceTextures';folder.mkdir(parents=True,exist_ok=True);rng=np.random.default_rng(20261215)
def noise(n,scale):
 a=rng.standard_normal((n,n));fy=np.fft.fftfreq(n)[:,None];fx=np.fft.fftfreq(n)[None,:];a=np.fft.ifft2(np.fft.fft2(a)*np.exp(-(fx*fx+fy*fy)*scale*scale)).real;return (a-a.mean())/(a.std()+1e-9)
n=2048;grain=noise(n,1.8);mottle=noise(n,32);rgb=np.clip(177+grain*16+mottle*7,110,233).astype('uint8');Image.fromarray(np.repeat(rgb[:,:,None],3,axis=2)).save(folder/'asphalt-aggregate.png')
n=1024;macro=noise(n,80);X,Y=np.meshgrid(np.arange(n)/n,np.arange(n)/n);seam=np.exp(-np.square(np.sin((X+.06*np.sin(Y*2*np.pi))*np.pi)*120));patch=np.clip(191+macro*14-seam*25,120,234).astype('uint8');Image.fromarray(np.repeat(patch[:,:,None],3,axis=2)).save(folder/'asphalt-macro.png');Image.new('L',(4,4),255).save(folder/'coast-white.png')
(folder/'provenance.json').write_text(json.dumps({'author':'Original Flightline deterministic mathematical asphalt aggregate/mottle/repair textures','license':'CC0-1.0','seed':20261215,'units':'Aggregate tile4m, macro tile64m; no reference imagery or third-party texture copied','files':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.glob('*.png')}},indent=2),encoding='utf-8');print('ASPHALT_TEXTURES_READY',flush=True)

