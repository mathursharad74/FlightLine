from pathlib import Path
import sys,math,json
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'Tools/CityPython'))
import numpy as np
from PIL import Image
O=R/'SourceAssets/CoastalSurfaces';rng=np.random.default_rng(17017216);n=512
fy=np.fft.fftfreq(n);fx=fy[:,None];radius=np.sqrt(fx*fx+fy[None,:]**2)
def noise(scale):
 a=np.fft.ifft2(np.fft.fft2(rng.standard_normal((n,n)))*np.exp(-(radius*scale)**2)).real;a=(a-a.mean())/(a.std()+1e-8);return np.clip(.5+a*.12,0,1)
arr=np.stack([noise(12)*.65+noise(2)*.35,noise(45)*.6+noise(8)*.4,noise(90),np.ones((n,n))],axis=2);Image.fromarray((arr*255).astype('uint8')).save(O/'CoastalDetail.png');Image.new('RGBA',(4,4),(0,0,0,255)).save(O/'CoastalMaskBlack.png')
(O/'art-provenance.json').write_text(json.dumps(dict(original=True,license='CC0-1.0',description='Periodic diffuse beach detail; decorative rock work deferred by user',seed=17017216),indent=2),encoding='utf-8');print('ORIGINAL_BEACH_DIFFUSE_READY')
