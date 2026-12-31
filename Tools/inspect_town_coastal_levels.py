from pathlib import Path
import sys,json,math
r=Path(__file__).resolve().parents[1];sys.path.insert(0,str(r/'Tools/CityPython'));import numpy as np
p=r/'SceneryRuntime/RegionalCities/Ground';index=json.loads((p/'index.json').read_text(encoding='utf-8'));rows={tuple(x['key']):x for x in index['tiles']};cs=json.loads((r/'SourceAssets/RegionalTowns/acceptance-cases.json').read_text(encoding='utf-8'))['cases']
for c in cs:
 if c['jurisdiction']!='QC':continue
 key=(math.floor(c['lon']*8),math.floor(c['lat']*8));q=rows[key];h=np.fromfile(p/q['file'],dtype='<f4');mask=np.fromfile(p/q['landmask_file'],dtype='uint8');w=h[(mask==0)&np.isfinite(h)];print(c['label'],key,len(w),np.percentile(w,[10,50,90]).tolist() if len(w) else [])
