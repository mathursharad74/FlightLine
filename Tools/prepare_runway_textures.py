"""Original, deterministic runway wear. No downloaded image pixels or terrain work."""
from pathlib import Path
import sys, json, hashlib
R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R/'Tools/CityPython'))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

folder = R/'SourceAssets/SurfaceTextures'
rng = np.random.default_rng(20261218)

# A 32m square of paving: low contrast lanes, resurfacing and broad sealed joints.
# Grain is sampled separately at4m, so broad color survives distant mip filtering.
n = 2048
x = np.arange(n, dtype=np.float32)[None, :]/n*32
y = np.arange(n, dtype=np.float32)[:, None]/n*32
white = rng.standard_normal((n,n))
f = np.fft.fftfreq(n)
spectrum = np.exp(-(f[:,None]**2+f[None,:]**2)*180**2)
coarse = np.fft.ifft2(np.fft.fft2(white)*spectrum).real
a = 192+coarse/(coarse.std()+1e-9)*3
lane = np.floor(x/3.55).astype(int)
tones = np.array([0,4,-5,2,-2,5,-3,1,0,0])
a = np.broadcast_to(a+tones[lane], (n,n)).copy()
# Tileable, irregular repair seams: at least5cm wide rather than subpixel grooves.
for s in (3.55,7.10,10.65,14.20,17.75,21.30,24.85,28.40):
    d = np.abs(x-s-.025*np.sin(y*2*np.pi/32*7)-.018*np.sin(y*2*np.pi/32*19))
    a -= 22*np.exp(-(d/.055)**2)
for s in (8,23):
    d = np.abs(y-s-.08*np.sin(x*2*np.pi/32*4))
    a -= 15*np.exp(-(d/.065)**2)
# Soft-edged rectangular resurfacing, not uniformly tiled concrete blocks.
for cx,cy,w,h in [(6,12,1.2,2.4),(20,26,2.1,3.8),(27,6,1.7,1.8)]:
    mask = np.clip((w/2-np.abs(x-cx))/.09,0,1)*np.clip((h/2-np.abs(y-cy))/.09,0,1)
    a -= mask*13
rgb = np.clip(a,115,225).astype('uint8')
Image.fromarray(np.repeat(rgb[:,:,None],3,axis=2)).save(folder/'runway-paving.png')

# Width-normalized, full-length touchdown wear atlas; broadly varied streaks have
# different starts, lengths and opacities. Mirrored end density, not mirrored pixels.
w,h = 1024,4096
wear = Image.new('L',(w,h),0)
d = ImageDraw.Draw(wear)
for end in (0,1):
    for _ in range(850):
        px = int(np.clip(rng.normal(.5,.105),.18,.82)*w)
        start = float(rng.uniform(.035,.19)); length=float(rng.uniform(.012,.145))
        yy0, yy1 = int(start*h), int((start+length)*h)
        if end: yy0,yy1=h-yy1,h-yy0
        width = int(rng.integers(1,5)); value=int(rng.integers(35,220))
        d.line([(px,yy0),(px+int(rng.integers(-2,3)),yy1)],fill=value,width=width)
wear = wear.filter(ImageFilter.GaussianBlur(1.15))
wear.save(folder/'runway-rubber.png')
preview = Image.new('RGB',(1024,512),(40,40,40))
preview.paste(Image.open(folder/'runway-paving.png').resize((512,512)),(0,0))
preview.paste(wear.resize((512,512)).convert('RGB'),(512,0))
out=R/'Saved/Validation/RunwayTexture-20261218';out.mkdir(parents=True,exist_ok=True)
preview.save(out/'source-preview.png')
data={'author':'Original Flightline mathematical paving and drawn stochastic rubber','license':'CC0-1.0','seed':20261218,'reference_only':['https://rexsimulations.com/airporttextures.html'],'copied_reference_pixels':False,'paving_world_size_m':32,'rubber_mapping':'normalized across width and full length; independent touchdown streaks both ends','files':{name:hashlib.sha256((folder/name).read_bytes()).hexdigest() for name in ['runway-paving.png','runway-rubber.png']}}
(folder/'runway-provenance.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
print(json.dumps(data,indent=2))

p=folder/'provenance.json'
if p.exists():
    previous=json.loads(p.read_text(encoding='utf-8'));previous['files'].update(data['files']);previous['runway_update']='runway-provenance.json';p.write_text(json.dumps(previous,indent=2)+'\n',encoding='utf-8')
