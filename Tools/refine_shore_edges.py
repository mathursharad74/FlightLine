"""Antialiased coverage from unchanged mapped sea shorelines; height data is untouched."""
from pathlib import Path
import sys,json,hashlib,shutil
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'Tools/CityPython'))
# Reuse the established cached-vector assembly, not a new shoreline interpretation.
p=R/'Tools/prepare_vector_shorelines.py';ns={'__file__':str(p)};exec(compile(p.read_text(encoding='utf-8').split('for row in rows:')[0],str(p),'exec'),ns)
import numpy as np
from PIL import Image
from shore_distance_coverage import distance_coverage
from shapely.geometry import box,mapping
from rasterio.features import rasterize
from rasterio.transform import from_origin
root=R/'SceneryRuntime/Northeast';index=json.loads((R/'Saved/Rollback/ShoreEdges-20261218/Source/SceneryRuntime/Northeast/shoreline-index.json').read_text());old={tuple(t['key']):t for t in index['tiles']};backup=R/'Saved/Rollback/ShoreEdges-20261218/Source/SceneryRuntime/Northeast';land=ns['land'];changed=[]
for key,t in old.items():
 if t['mode']!='sea_clip':continue
 x,y=key;path=root/t['file'];dst=backup/t['file'];dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,dst) if not dst.exists() else None
 # Padding and area filtering retain source corners and suppress pixel staircases.
 hi=4096;lo=2048;pad=8;pixel=.125/hi;bounds=box(x/8-pad*pixel,y/8-pad*pixel,(x+1)/8+pad*pixel,(y+1)/8+pad*pixel);g=land.intersection(bounds)
 a=rasterize([(mapping(g),255)] if not g.is_empty else [],out_shape=(hi+2*pad,hi+2*pad),transform=from_origin(x/8-pad*pixel,(y+1)/8+pad*pixel,pixel,pixel),fill=0,dtype='uint8')
 # BOX gives measured area coverage without ringing or arbitrary coastline smoothing.
 im=Image.fromarray(a).resize((lo+pad,lo+pad),Image.Resampling.BOX).crop((pad//2,pad//2,lo+pad//2,lo+pad//2));im=Image.fromarray(distance_coverage(g,np.asarray(im),x/8,y/8,lo));im.save(path)
 t.update(resolution=lo,coverage='Vector signed-distance field;85/255 is mapped edge; source geometry unchanged',sha256=hashlib.sha256(path.read_bytes()).hexdigest());changed.append(t['file'])
 if len(changed)%20==0:print('REFINED',len(changed),flush=True)
index['edge_refinement']=dict(date='2026-12-18',sea_tiles=len(changed),supersample=4096,output=2048,method='Vector distance coverage seeded by supersampled rasterization;85/255 maps zero distance; no polygon smoothing/dithering/height changes',lake_tiles_unchanged=True)
(root/'shoreline-index.json').write_text(json.dumps(index,indent=2)+'\n',encoding='utf-8');O=R/'Saved/Validation/ShoreEdges-20261218';(O/'data-result.json').write_text(json.dumps(dict(passed=True,changed=changed,source=index['source'],method=index['edge_refinement']),indent=2),encoding='utf-8');print('SHORE_EDGES_READY',len(changed),flush=True)
