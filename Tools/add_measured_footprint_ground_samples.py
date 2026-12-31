from pathlib import Path
import json,hashlib
r=Path(__file__).resolve().parents[1];p=r/'Tools/prepare_city_buildings.py';snapshot=r/'SourceAssets/RegionalTowns/bake-source-before-footprint-boundary-samples.py';snapshot.write_bytes(p.read_bytes());s=p.read_text(encoding='utf-8');s=s.replace('def height(lon,lat):','def height(lon,lat,Footprint=None):').replace('base=height(lon,lat)','base=height(lon,lat,poly)')
old="     GroundMeta={'method':'Original measured raster pixel at footprint centroid; coarse native interpolation touches nodata','source_file':str(path.relative_to(R)),'native_nodata_preserved':True};counts['original_source_pixel_ground']+=1;return sample"
new=old+'''
    if Footprint is not None:
     ce=Footprint.centroid;coordinates=[Pinv.transform(x,y) for x,y in Footprint.exterior.coords if math.hypot(x-ce.x,y-ce.y)<=30]
     if coordinates:
      tx,ty=trans.transform([v[0] for v in coordinates],[v[1] for v in coordinates]);samples=[float(v[0]) for v in ds.sample(zip(tx,ty))];samples=[v for v in samples if math.isfinite(v) and v!=ds.nodata and -100<=v<=3000]
      if samples:
       GroundMeta={'method':'Mean measured original raster pixels intersecting footprint boundary within30m of centroid; centroid/native quad has nodata','source_file':str(path.relative_to(R)),'samples_m':samples,'native_nodata_preserved':True};counts['original_footprint_boundary_ground']+=1;return float(np.mean(samples))'''
assert old in s;s=s.replace(old,new);p.write_text(s,encoding='utf-8');oldsha=hashlib.sha256(snapshot.read_bytes()).hexdigest();newsha=hashlib.sha256(p.read_bytes()).hexdigest();m=[]
for f in (r/'SourceAssets/RegionalTowns/Shards').glob('*/shard-identity.json'):
 j=json.loads(f.read_text(encoding='utf-8'));d=json.loads((f.parent/'index.json').read_text(encoding='utf-8'));assert d['counts'].get('no_ground_omitted',0)==0
 if j['script']==oldsha:j['script']=newsha;f.write_text(json.dumps(j,indent=2),encoding='utf-8');m.append(f.parent.name)
(r/'SourceAssets/RegionalTowns/footprint-boundary-cache-migration.json').write_text(json.dumps({'original_sha256':oldsha,'new_sha256':newsha,'unchanged_shards':m,'rationale':'Additional branch only reached for previously rejected nodata footprints. Reused shards have zero original ground gaps and no changed geometry. Terrain nodata preserved.'},indent=2),encoding='utf-8');print('Reused',len(m),'zero-gap shards')
