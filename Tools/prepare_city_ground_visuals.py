"""Original city ground cartography from mapped buildings, streets and water; never map screenshots."""
from pathlib import Path
import sys,json,math,hashlib
from functools import lru_cache
import concurrent.futures as cf
import threading
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'Tools/CityPython'));sys.stdout.reconfigure(encoding='utf-8')
import numpy as np,pyarrow.parquet as pq,shapely
import shapely.affinity
from shapely.geometry import shape,box,mapping
from shapely.ops import unary_union
from shapely.strtree import STRtree
from PIL import Image,ImageFilter
from rasterio.features import rasterize
from rasterio.transform import from_origin
S=R/'SourceAssets/RegionalCities';O=R/'SceneryRuntime/RegionalCities/Ground';regions=json.loads((S/'urban-acquisition-plan.json').read_text(encoding='utf-8'))['regions'];city=json.loads((S/'city-inventory.json').read_text(encoding='utf-8'))['cities'];core=json.loads((R/'SceneryRuntime/Northeast/index.json').read_text(encoding='utf-8'));extra=json.loads((O/'index.json').read_text(encoding='utf-8'));rows={tuple(x['key']):x for x in core['tiles']+extra['tiles']};supp={tuple(x['key']):x for x in extra['tiles']}
townmode='--towns' in sys.argv
from scenery_regions import expansion_regions
pipeline=(R/'scenery-profile.json').exists()
expansion=expansion_regions(R,regions) if pipeline else []
expansion_shapes=[shape(reg['query_union']) for reg in expansion];expansion_tree=STRtree(expansion_shapes)
if townmode and not pipeline:regions=[reg for reg in regions if reg['key'].startswith('towns-')]
occupied={tuple(k) for k in json.loads((R/'SourceAssets/RegionalTowns/ground-plan.json').read_text(encoding='utf-8'))['occupied_keys']} if townmode else set()
for kind in ['imagery','shoreline']:(O/kind).mkdir(exist_ok=True)
regboxes=[box(*r['bbox']) for r in regions];regtree=STRtree(regboxes);inventory={x['geoname_id']:x for x in city}
@lru_cache(maxsize=3)
def load_cached(i):
 reg=regions[i];p=S/'overture';bg=shapely.from_wkb(pq.read_table(p/(reg['key']+'-building.parquet'),columns=['geometry'])['geometry'].to_pylist());bg=[g for g in bg if g is not None and not g.is_empty];wg=shapely.from_wkb(pq.read_table(p/(reg['key']+'-water.parquet'),columns=['geometry'])['geometry'].to_pylist());wg=[g if g.is_valid else shapely.make_valid(g) for g in wg if g is not None and not g.is_empty]
 if townmode:wg=list(shapely.simplify(wg,.00002,preserve_topology=True)) # <=2.3m angular tolerance, below new raster pixel size; source data preserved.
 roadrows=pq.read_table(p/(reg['key']+'-segment.parquet'),columns=['geometry','class','road_flags','width_rules']).to_pylist();roads=[]
 widths={'motorway':26,'trunk':22,'primary':16,'secondary':13,'tertiary':10,'residential':8,'service':5,'unclassified':8,'living_street':6}
 lat=(reg['bbox'][1]+reg['bbox'][3])*.5;cos=math.cos(math.radians(lat));road_wkb=[];road_widths=[]
 for r in roadrows:
  flags=str(r.get('road_flags') or [])
  if 'is_tunnel' in flags:continue
  width=widths.get(r['class'],7)
  for rule in r.get('width_rules') or []:
   v=rule.get('value')
   if isinstance(v,(int,float)) and 2<=v<=60:width=v;break
  road_wkb.append(r['geometry']);road_widths.append(width)
 if road_wkb:
  source_roads=shapely.from_wkb(road_wkb);scaled=shapely.transform(source_roads,lambda a:a*np.array([cos,1.]));buffered=shapely.buffer(scaled,np.asarray(road_widths)/2/111320,quad_segs=2);roads=list(shapely.transform(buffered,lambda a:a/np.array([cos,1.])))
 return (bg,STRtree(bg),wg,STRtree(wg),roads,STRtree(roads),shape(reg['query_union']))
load_lock=threading.RLock()
def load(i):
 with load_lock:return load_cached(i)
prior_visuals={tuple(r['key']):r for r in json.loads((O/'visuals-index.json').read_text(encoding='utf-8'))['tiles']} if (O/'visuals-index.json').exists() else {}
visual=list(prior_visuals.values()) if townmode else [];keys=[]
for key in rows:
 if townmode and key in prior_visuals:
  tile=box(key[0]/8,key[1]/8,(key[0]+1)/8,(key[1]+1)/8)
  if not pipeline or not any(expansion_shapes[int(i)].intersection(tile).area>1e-12 for i in expansion_tree.query(tile)):continue
  prior_visuals.pop(key,None);visual=[row for row in visual if tuple(row['key'])!=key]
 tile=box(key[0]/8,key[1]/8,(key[0]+1)/8,(key[1]+1)/8)
 if len(regtree.query(tile)):keys.append(key)
print('CITY_VISUAL_PLAN',len(keys),'tiles',flush=True)
visualcache=R/'SourceAssets/RegionalTowns/visual-cache';visualcache.mkdir(exist_ok=True)
def build_visual(job):
 index,key=job
 x,y=key;tile=box(x/8,y/8,(x+1)/8,(y+1)/8);indices=[i for i in regtree.query(tile) if regboxes[int(i)].intersection(tile).area>1e-12];water=[];buildings=[];roads=[];clips=[];important=False
 cached=prior_visuals.get(key);cachedfile=visualcache/f'{x}_{y}.json'
 if townmode and not cached and cachedfile.exists():cached=json.loads(cachedfile.read_text(encoding='utf-8'))
 expected={regions[int(i)]['key'] for i in indices}
 if '--verify-workers' not in sys.argv and cached and set(cached['source_urban_regions'])==expected and (O/cached['image']).exists() and (O/cached['shore']).exists() and hashlib.sha256((O/cached['image']).read_bytes()).hexdigest()==cached['image_sha256'] and hashlib.sha256((O/cached['shore']).read_bytes()).hexdigest()==cached['shore_sha256']:
  if key in supp:supp[key]['landmask_sha256']=hashlib.sha256((O/supp[key]['landmask_file']).read_bytes()).hexdigest()
  return cached
 for i in indices:
  i=int(i);bg,bt,wg,wt,rg,rt,clip=load(i);clips.append(clip.intersection(tile));water.extend([wg[int(j)].intersection(tile) for j in wt.query(tile)]);buildings.extend([bg[int(j)] for j in bt.query(tile)]);roads.extend([rg[int(j)] for j in rt.query(tile)]);important|=any(inventory[k]['population_source_estimate']>=100000 for k in regions[i]['city_ids'])
 n=(1024 if key in occupied or (pipeline and len(buildings)>0) else 256) if townmode else (2048 if important else 1024);trans=from_origin(x/8,(y+1)/8,.125/n,.125/n)
 def burn(gs,n=n,all_touched=False):
  gs=[(mapping(g),255) for g in gs if not g.is_empty]
  return rasterize(gs,out_shape=(n,n),transform=from_origin(x/8,(y+1)/8,.125/n,.125/n),fill=0,dtype='uint8',all_touched=all_touched) if gs else np.zeros((n,n),np.uint8)
 footprint=burn(buildings,all_touched=True);paved=np.asarray(Image.fromarray(footprint).filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.GaussianBlur(7)),dtype=np.float32)/255;streets=burn(roads,all_touched=True).astype(np.float32)/255;alpha=burn(clips);alpha=np.asarray(Image.fromarray(alpha).filter(ImageFilter.GaussianBlur(16)))
 rgb=np.empty((n,n,3),np.float32)
 for channel,(green,urban) in enumerate(zip((66,87,54),(102,101,92))):rgb[:,:,channel]=green+(urban-green)*paved
 rgb*=1-streets[:,:,None]*.79;rgba=np.empty((n,n,4),np.uint8);rgba[:,:,:3]=np.clip(rgb,0,255).astype(np.uint8);rgba[:,:,3]=alpha;name=f'{x}_{y}';im=O/'imagery'/f'{name}.png';Image.fromarray(rgba).save(im)
 coverage=255-burn(water,n=1024);shore=O/'shoreline'/f'{name}.png';Image.fromarray(coverage).save(shore)
 if key in supp:
  mask=255-burn(water,n=451);mask=(mask>127).astype(np.uint8);mask=np.flipud(mask).copy();mp=O/supp[key]['landmask_file'];mp.write_bytes(mask.tobytes());supp[key]['landmask_sha256']=hashlib.sha256(mp.read_bytes()).hexdigest()
 sea_level=False
 if key in rows:
  root=O if key in supp else R/'SceneryRuntime/Northeast'
  h=np.fromfile(root/rows[key]['file'],dtype='<f4').reshape(451,451);wet=np.flipud(burn(water,n=451))>127;sample=h[wet&np.isfinite(h)];sea_level=len(sample)>=16 and abs(float(np.median(sample)))<=.25
 record={'sea_level_water':sea_level,'key':list(key),'image':f'imagery/{name}.png','shore':f'shoreline/{name}.png','image_sha256':hashlib.sha256(im.read_bytes()).hexdigest(),'shore_sha256':hashlib.sha256(shore.read_bytes()).hexdigest(),'pixels':n,'source_urban_regions':[regions[int(i)]['key'] for i in indices]}
 if townmode:cachedfile.write_text(json.dumps(record),encoding='utf-8')
 if index%20==0:print('CITY_VISUAL_TILE',index+1,'/',len(keys),flush=True)
 return record
if __name__=='__main__':
 workers=json.loads((R/'scenery-profile.json').read_text())['workers']['visuals'] if pipeline else (3 if townmode else 1)
 print('CITY_VISUAL_PROCESSES',workers,flush=True)
 jobs=sorted(keys,key=lambda k:(k[0]//8,k[1]//8,k[0],k[1]));verify='--verify-workers' in sys.argv;expected_records={}
 if verify:
  jobs=[k for k in jobs if (visualcache/f'{k[0]}_{k[1]}.json').exists()][:3];assert len(jobs)==3
  expected_records={k:json.loads((visualcache/f'{k[0]}_{k[1]}.json').read_text()) for k in jobs}
 with cf.ProcessPoolExecutor(max_workers=workers) as pool:
  for completed,record in enumerate(pool.map(build_visual,enumerate(jobs)),1):
   visual.append(record);key=tuple(record['key'])
   if verify:
    assert all(record[f]==expected_records[key][f] for f in ('image_sha256','shore_sha256','pixels','sea_level_water')),('Worker output changed',key)
   if key in supp:supp[key]['landmask_sha256']=hashlib.sha256((O/supp[key]['landmask_file']).read_bytes()).hexdigest()
   if completed%100==0:print('CITY_VISUAL_COMPLETED',completed,'/',len(keys),flush=True)
 if verify:print('CITY_VISUAL_WORKER_EQUIVALENCE_PASS',len(jobs),flush=True);sys.exit(0)
 extra['tiles']=[supp[tuple(x['key'])] for x in extra['tiles']];(O/'index.partial.json').write_text(json.dumps(extra,indent=2),encoding='utf-8');(O/'index.partial.json').replace(O/'index.json');(O/'visuals-index.json').write_text(json.dumps({'schema':1,'method':'Original cartographic paved lots/mapped streets/green undeveloped land with actual water coverage; no aerial photography outside existing MA imagery','license':'Derived Overture ODbL1.0 data; original palette/art code separate','tiles':visual},indent=2),encoding='utf-8');print('CITY_VISUALS_COMPLETE',len(visual),flush=True)
