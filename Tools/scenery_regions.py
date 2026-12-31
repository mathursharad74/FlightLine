"""Shared region selection for standalone and profile-driven preparation tools."""
import json
def expansion_regions(root,regions):
 p=root/'expansion-keys.json'
 if p.exists():
  keys=set(json.loads(p.read_text(encoding='utf-8-sig')));return [x for x in regions if x['key'] in keys]
 return [x for x in regions if x['key'].startswith('towns-')]
def polygons(root):
 import shapely,pyarrow.parquet as pq
 from shapely.geometry import shape
 from shapely.ops import unary_union
 s=root/'SourceAssets/RegionalCities';p=s/'scenery-regions.geojson'
 if p.exists():return {x['properties']['code']:shape(x['geometry']) for x in json.loads(p.read_text())['features']}
 us={x['properties']['STUSAB']:shape(x['geometry']) for x in json.loads((s/'six-state-boundaries.geojson').read_text())['features']}
 us['QC']=unary_union([shapely.from_wkb(x['geometry']) for x in pq.read_table(s/'canada-provinces.parquet',columns=['region','geometry']).to_pylist() if x['region']=='CA-QC']);return us
def canada_codes(root):
 p=root/'scenery-profile.json'
 return {x.split('-')[1] for x in json.loads(p.read_text())['regions'] if x.startswith('CA-')} if p.exists() else {'QC'}
