from pathlib import Path
import json,hashlib
r=Path(__file__).resolve().parents[1];p=r/'Tools/prepare_city_buildings.py';archive=r/'SourceAssets/RegionalTowns/bake-source-before-original-pixel-fallback.py';archive.write_bytes(p.read_bytes());s=p.read_text(encoding='utf-8-sig');s=s.replace('import shapely\n','import shapely\nimport rasterio\nfrom rasterio.windows import Window\n')
s=s.replace("terrain[tuple(row['key'])]=(root/row['file'],row.get('vertical_datum','NAVD88'))", "terrain[tuple(row['key'])]=(root/row['file'],row.get('vertical_datum','NAVD88'),row.get('source_file'))")
s=s.replace('def height(lon,lat):\n key=', '''GroundMeta=None
@lru_cache(maxsize=8)
def original_dem(key):
 source=terrain[key][2]
 if not source:return None
 p=R/source
 if not p.exists():p=R/'SourceAssets/Northeast/usgs-1arcsecond'/Path(source).name
 if not p.exists():return None
 ds=rasterio.open(p);return ds,Transformer.from_crs(4326,ds.crs,always_xy=True),p

def height(lon,lat):
 global GroundMeta
 GroundMeta=None
 key=''')
s=s.replace("if not np.isfinite(q).all():return None", '''if not np.isfinite(q).all():
  original=original_dem(key)
  if original:
   ds,trans,path=original;xx,yy=trans.transform(lon,lat);rr,cc=ds.index(xx,yy)
   if 0<=rr<ds.height and 0<=cc<ds.width:
    sample=float(ds.read(1,window=Window(cc,rr,1,1))[0,0])
    if math.isfinite(sample) and sample!=ds.nodata and -100<=sample<=3000:
     GroundMeta={'method':'Original measured raster pixel at footprint centroid; coarse native interpolation touches nodata','source_file':str(path.relative_to(R)),'native_nodata_preserved':True};counts['original_source_pixel_ground']+=1;return sample
  return None''')
s=s.replace("'native_height':h,'height_source':height_source,", "'native_height':h,'height_source':height_source,**({'ground_sampling':GroundMeta} if GroundMeta else {}),")
p.write_text(s,encoding='utf-8');old=hashlib.sha256(archive.read_bytes()).hexdigest();new=hashlib.sha256(p.read_bytes()).hexdigest();migrated=[]
for folder in (r/'SourceAssets/RegionalTowns/Shards').iterdir():
 identity=folder/'shard-identity.json'
 if not identity.exists():continue
 meta=json.loads(identity.read_text(encoding='utf-8'));j=json.loads((folder/'index.json').read_text(encoding='utf-8'));assert j['counts'].get('no_ground_omitted',0)==0
 if meta['script']==old:meta['script']=new;identity.write_text(json.dumps(meta,indent=2),encoding='utf-8');migrated.append(folder.name)
(r/'SourceAssets/RegionalTowns/fallback-cache-migration.json').write_text(json.dumps({'original_baker_sha256':old,'new_baker_sha256':new,'original_baker_snapshot':str(archive.relative_to(r)),'reused_zero_gap_shards':migrated,'rationale':'Only previously invalid native4-corner samples enter new original-raster fallback. Every reused shard has zero previous ground gaps; geometry/provenance unchanged. Nodata arrays are preserved, never filled with zero.'},indent=2),encoding='utf-8');print('Reused verified zero-gap shards:',len(migrated))
