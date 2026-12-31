from pathlib import Path
import sys,json,math
r=Path(__file__).resolve().parents[1];sys.path.insert(0,str(r/'Tools/CityPython'));import shapely,pyarrow.parquet as pq
s=r/'SourceAssets/RegionalCities';p=(-61.14457,47.83796);water=pq.read_table(s/'overture/towns-qc--62_46-water.parquet',columns=['id','geometry','class','subtype','is_salt']).to_pylist()
print('WATER',[(v['id'],v['class'],v['subtype'],v['is_salt']) for v in water if shapely.covers(shapely.from_wkb(v['geometry']),shapely.Point(*p))])
inv=json.loads((s/'city-inventory.json').read_text(encoding='utf-8'))['cities'];near=sorted([(math.hypot((c['lon']-p[0])*math.cos(math.radians(p[1])),c['lat']-p[1])*111.1,c['name'],c['jurisdiction'],c['geoname_id']) for c in inv])[:5];print('NEAREST_SETTLEMENTS',near)
ids={'660b9b77-89d4-4830-9133-aee61ce4d1c8','b4e8faf8-bcc7-4406-a985-c9025fe201a7'}
for b in pq.ParquetFile(s/'overture/towns-qc--62_46-building.parquet').iter_batches():
 for v in b.to_pylist():
  if v['id'] in ids:print('BUILDING',{k:v.get(k) for k in ['id','class','height','sources']})
