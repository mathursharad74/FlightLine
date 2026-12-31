from pathlib import Path
import json,hashlib
r=Path(__file__).resolve().parents[1];p=r/'Tools/prepare_city_buildings.py';snap=r/'SourceAssets/RegionalTowns/bake-source-before-bounded-neighbor-estimates.py';snap.write_bytes(p.read_bytes());s=p.read_text(encoding='utf-8');old="       GroundMeta={'method':'Mean measured original raster pixels intersecting footprint boundary within30m of centroid; centroid/native quad has nodata','source_file':str(path.relative_to(R)),'samples_m':samples,'native_nodata_preserved':True};counts['original_footprint_boundary_ground']+=1;return float(np.mean(samples))"
new=old+'''
    if ds.crs.is_projected:
     window=Window(max(0,cc-3),max(0,rr-3),min(7,ds.width-max(0,cc-3)),min(7,ds.height-max(0,rr-3)));patch=ds.read(1,window=window);near=[]
     for iy in range(patch.shape[0]):
      for ix in range(patch.shape[1]):
       value=float(patch[iy,ix]);px,py=ds.xy(int(window.row_off)+iy,int(window.col_off)+ix);distance=math.hypot(px-xx,py-yy)
       if math.isfinite(value) and value!=ds.nodata and -100<=value<=3000 and distance<=40:near.append((distance,value))
     near=sorted(near)[:4]
     if near and max(v for _,v in near)-min(v for _,v in near)<=10:
      weights=[1/max(1,d) for d,_ in near];estimate=sum(w*v for w,(_,v) in zip(weights,near))/sum(weights)
      GroundMeta={'method':'Bounded measured-neighbor ground estimate: original raster void; up to4nearest measured pixels within40m, local range<=10m','source_file':str(path.relative_to(R)),'source_samples_distance_height_m':near,'native_nodata_preserved':True};counts['bounded_measured_neighbor_ground']+=1;return estimate'''
assert old in s;s=s.replace(old,new);s=s.replace("|(4 if min_h>0 else 0)|roof_mode", "|(4 if min_h>0 else 0)|roof_mode|(32 if GroundMeta and GroundMeta['method'].startswith('Bounded') else 0)");p.write_text(s,encoding='utf-8');oldsha=hashlib.sha256(snap.read_bytes()).hexdigest();newsha=hashlib.sha256(p.read_bytes()).hexdigest();m=[]
for f in (r/'SourceAssets/RegionalTowns/Shards').glob('*/shard-identity.json'):
 j=json.loads(f.read_text(encoding='utf-8'));d=json.loads((f.parent/'index.json').read_text(encoding='utf-8'));assert d['counts'].get('no_ground_omitted',0)==0
 if j['script']==oldsha:j['script']=newsha;f.write_text(json.dumps(j,indent=2),encoding='utf-8');m.append(f.parent.name)
(r/'SourceAssets/RegionalTowns/bounded-ground-cache-migration.json').write_text(json.dumps({'old_sha256':oldsha,'new_sha256':newsha,'reused_zero_gap_shards':m,'rationale':'Only previously rejected original-raster voids enter bounded neighbor method; native DEM holes are unchanged, neighbor distances/range recorded and native flagbit5 marks estimate.'},indent=2),encoding='utf-8')
