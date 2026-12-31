import json
from pathlib import Path
import numpy as np
from PIL import Image
rows=[]
for mode in (4,2,1):
 p=Path(f'Saved/Validation/PausedHUD/AA-{mode}')
 files=[p/f'paused-repeat-{i}.png' for i in range(3)]
 if not all(f.exists() for f in files):continue
 a=[np.asarray(Image.open(f).convert('RGB'),dtype=np.float32)[420:600,820:1100] for f in files]
 chroma=[np.maximum(0,x[:,:,1]-np.maximum(x[:,:,0],x[:,:,2])) for x in a]
 mask=np.maximum.reduce(chroma)>15
 delta=[np.abs(chroma[i]-chroma[i-1])[mask] for i in (1,2)]
 rows.append(dict(aa_method=mode,hud_pixels=int(mask.sum()),mean_green_chroma_delta=float(np.mean(delta)),p95_green_chroma_delta=float(np.percentile(delta,95)),max_green_chroma_delta=float(np.max(delta)),scope='Fixed paused HUD green pixels, two 1-second comparisons; not all-angle or motion acceptance'))
print(json.dumps(rows,indent=2))
Path('Saved/Validation/PausedHUD/comparison.json').write_text(json.dumps(rows,indent=2))
