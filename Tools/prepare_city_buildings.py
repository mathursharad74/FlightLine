"""Bake mapped city footprints into compact, licensed offline tiles; preserve Boston originals."""
from pathlib import Path
import sys,json,math,hashlib,struct,collections,time,gzip,shutil
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'Tools/CityPython'));sys.stdout.reconfigure(encoding='utf-8')
import numpy as np,pyarrow.parquet as pq,mapbox_earcut as earcut
import shapely
import rasterio
from rasterio.windows import Window
from shapely.geometry import shape,Polygon,Point,box
from shapely.ops import transform,unary_union
from shapely.geometry.polygon import orient
from shapely.strtree import STRtree
from shapely.prepared import prep
from pyproj import CRS,Transformer
from functools import lru_cache
S=R/'SourceAssets/RegionalCities';RuntimeO=R/'SceneryRuntime/RegionalCities';Shard=next((a.split('=',1)[1] for a in sys.argv if a.startswith('--shard=')),None);O=(R/'SourceAssets/RegionalTowns/Shards'/Shard) if Shard else RuntimeO;O.mkdir(parents=True,exist_ok=True);(O/'Buildings').mkdir(exist_ok=True)
if (O/'ground-gaps.jsonl').exists():(O/'ground-gaps.jsonl').unlink()
report=json.loads((S/'acquisition-report.json').read_text(encoding='utf-8'));assert report['complete'];inv=json.loads((S/'city-inventory.json').read_text(encoding='utf-8'));regions=json.loads((S/'urban-acquisition-plan.json').read_text(encoding='utf-8'))['regions'];P=Transformer.from_crs(4326,CRS.from_proj4('+proj=aeqd +lat_0=42.35105816666667 +lon_0=-71.01179388888889 +y_0=-800 +ellps=WGS84 +units=m'),always_xy=True)
from scenery_regions import polygons
legal=prep(unary_union(list(polygons(R).values())))
Pinv=Transformer.from_crs(P.target_crs,4326,always_xy=True)
terrain={}
for root in [R/'SceneryRuntime/Northeast',RuntimeO/'Ground']:
 for row in json.loads((root/'index.json').read_text(encoding='utf-8'))['tiles']:terrain[tuple(row['key'])]=(root/row['file'],row.get('vertical_datum','NAVD88'),row.get('source_file'))
@lru_cache(maxsize=80)
def dem(key):return np.fromfile(terrain[key][0],dtype='<f4').reshape(451,451)
GroundMeta=None
@lru_cache(maxsize=8)
def original_dem(key):
 source=terrain[key][2]
 if not source:return None
 p=R/source
 if not p.exists():p=R/'SourceAssets/Northeast/usgs-1arcsecond'/Path(source).name
 if not p.exists():return None
 ds=rasterio.open(p);return ds,Transformer.from_crs(4326,ds.crs,always_xy=True),p

def height(lon,lat,Footprint=None):
 global GroundMeta
 GroundMeta=None
 key=(math.floor(lon*8),math.floor(lat*8))
 if key not in terrain:return None
 a=dem(key);u=min(450,max(0,(lon-key[0]/8)*3600));v=min(450,max(0,(lat-key[1]/8)*3600));x=min(449,int(u));y=min(449,int(v));u-=x;v-=y;q=a[y:y+2,x:x+2]
 if not np.isfinite(q).all():
  original=original_dem(key)
  if original:
   ds,trans,path=original;xx,yy=trans.transform(lon,lat);rr,cc=ds.index(xx,yy)
   if 0<=rr<ds.height and 0<=cc<ds.width:
    sample=float(ds.read(1,window=Window(cc,rr,1,1))[0,0])
    if math.isfinite(sample) and sample!=ds.nodata and -450<=sample<=9000:
     GroundMeta={'method':'Original measured raster pixel at footprint centroid; coarse native interpolation touches nodata','source_file':str(path.relative_to(R)),'native_nodata_preserved':True};counts['original_source_pixel_ground']+=1;return sample
    if Footprint is not None:
     ce=Footprint.centroid;coordinates=[Pinv.transform(x,y) for x,y in Footprint.exterior.coords if math.hypot(x-ce.x,y-ce.y)<=30]
     if coordinates:
      tx,ty=trans.transform([v[0] for v in coordinates],[v[1] for v in coordinates]);samples=[float(v[0]) for v in ds.sample(zip(tx,ty))];samples=[v for v in samples if math.isfinite(v) and v!=ds.nodata and -450<=v<=9000]
      if samples:
       GroundMeta={'method':'Mean measured original raster pixels intersecting footprint boundary within30m of centroid; centroid/native quad has nodata','source_file':str(path.relative_to(R)),'samples_m':samples,'native_nodata_preserved':True};counts['original_footprint_boundary_ground']+=1;return float(np.mean(samples))
    if ds.crs.is_projected:
     window=Window(max(0,cc-3),max(0,rr-3),min(7,ds.width-max(0,cc-3)),min(7,ds.height-max(0,rr-3)));patch=ds.read(1,window=window);near=[]
     for iy in range(patch.shape[0]):
      for ix in range(patch.shape[1]):
       value=float(patch[iy,ix]);px,py=ds.xy(int(window.row_off)+iy,int(window.col_off)+ix);distance=math.hypot(px-xx,py-yy)
       if math.isfinite(value) and value!=ds.nodata and -450<=value<=9000 and distance<=40:near.append((distance,value))
     near=sorted(near)[:4]
     if near and max(v for _,v in near)-min(v for _,v in near)<=10:
      weights=[1/max(1,d) for d,_ in near];estimate=sum(w*v for w,(_,v) in zip(weights,near))/sum(weights)
      GroundMeta={'method':'Bounded measured-neighbor ground estimate: original raster void; up to4nearest measured pixels within40m, local range<=10m','source_file':str(path.relative_to(R)),'source_samples_distance_height_m':near,'native_nodata_preserved':True};counts['bounded_measured_neighbor_ground']+=1;return estimate
  return None
 return float(q[0,0]*(1-u)*(1-v)+q[0,1]*u*(1-v)+q[1,0]*(1-u)*v+q[1,1]*u*v)
# Legacy Boston coverage stays in its existing separately authored meshes.
legacy=[]
for b in json.loads((R/'SourceAssets/buildings-corrected.json').read_text(encoding='utf-8')):
 pts=[(x/82300-71.01179388888889,(y+800)/111320+42.35105816666667) for x,y in b['points']]
 g=Polygon(pts,[[ (x/82300-71.01179388888889,(y+800)/111320+42.35105816666667) for x,y in h] for h in b.get('holes',[])])
 if not g.is_valid:g=shapely.make_valid(g)
 legacy.append(shapely.transform(g,P.transform,interleaved=False).buffer(1.5))
legacy_tree=STRtree(legacy)
seen=set();buffers={};counts=collections.Counter();tile_stats={};sources_used=collections.Counter();height_sources=collections.Counter();cityrecords=[]
append='--append' in sys.argv
if append:
 if not (O/'building-provenance.jsonl').exists() and (O/'building-provenance.jsonl.gz').exists():
  with gzip.open(O/'building-provenance.jsonl.gz','rb') as src,(O/'building-provenance.jsonl').open('wb') as dest:shutil.copyfileobj(src,dest)
 prior=json.loads((O/'index.json').read_text(encoding='utf-8'));counts.update(prior['counts']);height_sources.update(prior['height_sources'])
 for q in prior['source_attribution']:sources_used[(q['dataset'],q['license'])]=q['uses']
 for q in prior['tiles']:
  key=tuple(q['key']);buffers[key]=bytearray((O/q['file']).read_bytes()[12:]);tile_stats[key]={k:q[k] for k in ['buildings','max_height_m','rectangles']}
 for line in (O/'building-provenance.jsonl').open(encoding='utf-8'):seen.add(json.loads(line)['id'])
 regions=[q for q in regions if q['key'].startswith('towns-' if '--towns' in sys.argv else 'urban-extra-')]
 print('APPEND_EXISTING',len(seen),'source IDs',len(regions),'extra regions',flush=True)
featuredb=(O/'building-provenance.jsonl').open('a' if append else 'w',encoding='utf-8')
HEADER=struct.Struct('<Q11f4BIII');# id, centerE/N, ground, height,minheight,area,rectangleL/W/yaw,foundation,roofheight,material/flags/R/G,point/ring/roof counts
# Color is a deterministic original material-class palette; source facade color is retained in provenance.
material_names=['Brick','Stone','Glass'];START=time.time()
def clean_number(x):
 try:v=float(x);return v if math.isfinite(v) else None
 except (TypeError,ValueError):return None
def process(row,kind,clip,part_coverage=None):
 id=row['id']
 if id in seen:counts['duplicate_source_ids']+=1;return
 counts['source_features']+=1
 if row.get('is_underground'):counts['underground_omitted']+=1;return
 g=shapely.from_wkb(row['geometry'])
 if not g.is_valid:g=shapely.make_valid(g)
 if g.is_empty:return
 center=g.representative_point()
 if not clip.covers(center) or not legal.covers(center):counts['outside_city_or_jurisdiction']+=1;return
 seen.add(id)
 projected=shapely.transform(g,P.transform,interleaved=False)
 if projected.is_valid and projected.area>0:
  hits=legacy_tree.query(projected)
  if len(hits) and unary_union([legacy[int(j)] for j in hits]).intersection(projected).area/projected.area>.35:
   counts['retained_boston_legacy_parts']+=1;return
 if part_coverage is not None:
  projected=projected.difference(part_coverage)
  if projected.is_empty:counts['parent_covered_by_parts']+=1;return
 polys=[projected] if projected.geom_type=='Polygon' else [p for p in getattr(projected,'geoms',[]) if p.geom_type=='Polygon']
 h=clean_number(row.get('height'));floors=clean_number(row.get('num_floors'));cls=row.get('class') or row.get('subtype') or 'unknown';height_source='source_height'
 if h is None or not 1<=h<=650:
  h=min(150,max(3,floors*3.1)) if floors and 0<floors<100 else {'house':7.5,'detached':7.5,'apartments':15.,'commercial':10.,'industrial':8.,'warehouse':8.,'retail':7.,'school':11.,'hospital':18.,'office':18.}.get(cls,8.)
  height_source='source_floors_estimate' if floors and 0<floors<100 else 'class_estimate'
 min_h=clean_number(row.get('min_height')) or 0.;min_h=max(0,min(min_h,h-.5));roof_h=clean_number(row.get('roof_height')) or 0.;roof_h=max(0,min(roof_h,h*.6))
 mat=2 if h>=45 or cls in ['office','hotel'] else 0 if cls in ['house','detached','apartments','school'] else 1
 for poly_index,poly in enumerate(polys):
  if poly.area<12:counts['small_parts_omitted']+=1;continue
  poly=orient(poly,sign=1.);ce=poly.centroid;lon,lat=Pinv.transform(ce.x,ce.y);base=height(lon,lat,poly)
  if base is None:
   counts['no_ground_omitted']+=1
   with (O/'ground-gaps.jsonl').open('a',encoding='utf-8') as gap:gap.write(json.dumps({'id':id,'part':poly_index,'lon':lon,'lat':lat,'area':float(poly.area),'class':cls,'projected_geometry_wkt':poly.wkt})+'\n')
   continue
  rings=[list(poly.exterior.coords)[:-1]]+[list(x.coords)[:-1] for x in poly.interiors];points=np.asarray([p for ring in rings for p in ring],dtype=np.float64);ends=np.cumsum([len(x) for x in rings],dtype=np.uint32)
  if len(points)>50000:counts['overlarge_source_rings_omitted']+=1;continue
  rectangle=poly.minimum_rotated_rectangle;rc=np.asarray(rectangle.exterior.coords)[:4];fit=(not poly.interiors and poly.area/rectangle.area>.985 and poly.hausdorff_distance(rectangle)<.75)
  if fit:
   ce=rectangle.centroid;length=float(np.linalg.norm(rc[1]-rc[0]));width=float(np.linalg.norm(rc[2]-rc[1]));direction=rc[1]-rc[0];yaw=math.degrees(math.atan2(direction[0],direction[1]));pts=np.empty((0,2),np.float32);tri=np.empty(0,np.uint32);ends=np.empty(0,np.uint32)
  else:
   length=width=yaw=0.;pts=(points-[ce.x,ce.y]).astype('<f4');tri=earcut.triangulate_float64(points,ends)
   if len(tri)==0:counts['failed_triangulation']+=1;continue
   # Roof triangles must be CCW east/north so swapped Unreal north/east faces point up.
   ts=tri.reshape(-1,3);a=points[ts[:,0]];b=points[ts[:,1]];c=points[ts[:,2]];cross=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0]);area=abs(cross).sum()*.5
   if abs(area-poly.area)>max(.05,poly.area*.0001):counts['roof_area_failures']+=1;continue
   bad=cross<0;tmp=ts[bad,1].copy();ts[bad,1]=ts[bad,2];ts[bad,2]=tmp;tri=ts.astype('<u4').ravel();counts['courtyard_rings']+=len(rings)-1
  key=(math.floor(ce.x/2000),math.floor(ce.y/2000));origin=(key[0]*2000,key[1]*2000);sid=int.from_bytes(hashlib.blake2b((id+':'+str(poly_index)).encode(),digest_size=8).digest(),'little');roof_mode=16 if fit and row.get('roof_shape')=='hipped' else 8 if fit and (row.get('roof_shape') in ['gabled','gable'] or (not row.get('roof_shape') and cls in ['house','detached'] and h<14 and poly.area<450)) else 0
  rendered_roof_h=(roof_h if roof_h>0 else min(2.8,h*.25)) if roof_mode else 0.;flags=(1 if fit else 0)|(2 if height_source=='source_height' else 0)|(4 if min_h>0 else 0)|roof_mode|(32 if GroundMeta and GroundMeta['method'].startswith('Bounded') else 0)
  data=HEADER.pack(sid,ce.x-origin[0],ce.y-origin[1],base,h,min_h,float(poly.area),length,width,yaw,1.,rendered_roof_h,mat,flags,0,0,len(pts),len(ends),len(tri))+pts.tobytes()+ends.astype('<u4').tobytes()+tri.tobytes();buffers.setdefault(key,bytearray()).extend(data);st=tile_stats.setdefault(key,{'buildings':0,'max_height_m':0,'rectangles':0});st['buildings']+=1;st['max_height_m']=max(st['max_height_m'],h);st['rectangles']+=int(fit);counts['baked_parts']+=1;counts['rectangular_instances']+=int(fit);height_sources[height_source]+=1
  featuredb.write(json.dumps({'id':id,'part':poly_index,'tile':list(key),'native_height':h,'height_source':height_source,**({'ground_sampling':GroundMeta} if GroundMeta else {}),'class':cls,'source_facade_color':row.get('facade_color'),'source_roof_color':row.get('roof_color'),'sources':row.get('sources')},separators=(',',':'),ensure_ascii=False)+'\n')
  for x in row.get('sources') or []:sources_used[(x.get('dataset','unknown'),x.get('license','unknown'))]+=1
if Shard:regions=[q for q in regions if q['key']==Shard];assert len(regions)==1
for reg in regions:
 clip=prep(shape(reg['query_union']));part_path=S/'overture'/(reg['key']+'-building_part.parquet');parts={};part_rows=[]
 pf=pq.ParquetFile(part_path)
 for batch in pf.iter_batches(batch_size=8192):
  for row in batch.to_pylist():
   part_rows.append(row);pid=row.get('building_id')
   if pid:parts.setdefault(pid,[]).append(row['geometry'])
 for row in part_rows:process(row,'part',clip)
 for batch in pq.ParquetFile(S/'overture'/(reg['key']+'-building.parquet')).iter_batches(batch_size=4096):
  for row in batch.to_pylist():
   coverage=None
   if row['id'] in parts:
    coverage=shapely.transform(unary_union([shapely.from_wkb(w) for w in parts[row['id']]]),P.transform,interleaved=False)
   process(row,'building',clip,coverage)
 print('BAKED_CLUSTER',reg['key'],'/',len(regions),'parts',counts['baked_parts'],'elapsed',round(time.time()-START),flush=True)
featuredb.close();rows=[]
for key,b in sorted(buffers.items()):
 p=O/'Buildings'/f'{key[0]}_{key[1]}.bin';p.write_bytes(b'FLCITY2\0'+struct.pack('<I',tile_stats[key]['buildings'])+b);rows.append({'key':list(key),'file':f'Buildings/{key[0]}_{key[1]}.bin','sha256':hashlib.sha256(p.read_bytes()).hexdigest(),**tile_stats[key]})
cityrows=[]
for c in ([] if Shard else inv['cities']):
 e,n=P.transform(c['lon'],c['lat']);q=dict(c);q.update(east_m=e,north_m=n);cityrows.append(q)
manifest={'schema':2,'coordinates':'WGS84 ellipsoidal AEQD centered Logan; north offset -800m chart matches runtime','tile_size_m':2000,'record_format':'<Q11f4BIII then point<float2>[] ringend<uint32>[] roofindex<uint32>[]; float centerE/N,ground,height,minheight,area,rectangleLength/Width/yaw,foundation,roofHeight; flags bit0rectangle bit1sourceHeight bit2elevated bit3gable bit4hipped','source_release':report['release'],'license':'ODbL1.0','height_policy':'Source-provided height where present (may be ML estimate), source floors or explicit class fallback otherwise','counts':dict(counts),'height_sources':dict(height_sources),'source_attribution':[{'dataset':k[0],'license':k[1],'uses':v} for k,v in sources_used.items()],'cities':cityrows,'tiles':rows,'complete_acquisition':True,'coverage_scope':str(len(cityrows))+' mapped city/urban-center envelopes, not every municipality/road/facade in six states or full Quebec rural terrain'}
(O/'index.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False),encoding='utf-8');
if not Shard:(S/'bake-report.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False),encoding='utf-8');print('CITY_BUILDINGS_COMPLETE',dict(counts),len(rows),'tiles',flush=True)
