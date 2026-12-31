"""Audit complete queried town footprint coverage, native tiles and settlement anchors."""
from pathlib import Path
import sys,json,hashlib,struct,math,collections
r=Path(__file__).resolve().parents[1];sys.path.insert(0,str(r/'FdmRuntime'));import geography
s=r/'SourceAssets/RegionalCities';o=r/'SceneryRuntime/RegionalCities';t=r/'SourceAssets/RegionalTowns';out=r/'Saved/Validation/AllTowns-20261215';out.mkdir(parents=True,exist_ok=True)
d=json.loads((o/'index.json').read_text(encoding='utf-8'));inv=json.loads((s/'city-inventory.json').read_text(encoding='utf-8'));assert len(d['cities'])==len(inv['cities'])==16095;assert d['town_expansion']['additional_envelopes']==132
acq=json.loads((s/'acquisition-report.json').read_text(encoding='utf-8'));assert acq['complete'] and len(acq['files'])==756;assert json.loads((t/'plan-report.json').read_text(encoding='utf-8'))['administrative_uncovered_square_degrees']==0
exceptions=json.loads((t/'coverage-exceptions.json').read_text(encoding='utf-8'));assert d['counts'].get('no_ground_omitted',0)==len(exceptions['unresolved_offshore_structures'])==2;assert d['counts'].get('failed_triangulation',0)==d['counts'].get('roof_area_failures',0)==0
cache=out/'geometry-audit.json'
if not cache.exists():raise RuntimeError('Run validate_town_geometry.py before final ground acceptance')
gm=json.loads(cache.read_text(encoding='utf-8'));assert gm['passed'] and gm['native_index_sha256']==hashlib.sha256((o/'index.json').read_bytes()).hexdigest();total=gm['building_parts'];shape=collections.Counter(gm['shape_counts']);anchors=gm['anchors'];no_nearby=gm['no_nearby']
g=json.loads((o/'Ground/index.json').read_text(encoding='utf-8'));assert g['town_support_complete'];datums=collections.Counter()
for row in g['tiles']:
 datums[row['vertical_datum']]+=1
 for key,field in [('file','sha256'),('landmask_file','landmask_sha256')]:assert hashlib.file_digest((o/'Ground'/row[key]).open('rb'),'sha256').hexdigest()==row[field],row['key']
v=json.loads((o/'Ground/visuals-index.json').read_text(encoding='utf-8'))
for row in v['tiles']:
 for key,field in [('image','image_sha256'),('shore','shore_sha256')]:assert hashlib.file_digest((o/'Ground'/row[key]).open('rb'),'sha256').hexdigest()==row[field]
p=json.loads((o/'provenance-index.json').read_text(encoding='utf-8'));assert hashlib.file_digest((o/p['file']).open('rb'),'sha256').hexdigest()==p['compressed_sha256']
report={'passed':True,'settlement_entries':len(anchors),'by_jurisdiction':dict(collections.Counter(c['jurisdiction'] for c in d['cities'])),'unsupported_offshore_structures':exceptions['unresolved_offshore_structures'],'building_parts':total,'native_tiles':len(d['tiles']),'shape_counts':dict(shape),'height_sources':d['height_sources'],'supplemental_ground_tiles':len(g['tiles']),'ground_datums':dict(datums),'cartographic_ground_tiles':len(v['tiles']),'settlements_without_mapped_parts_in_surrounding_10km_square':no_nearby,'source_geometry_queries_cover_administrative_region':True,'anchors':anchors,'limits':'All current named settlement records without a population cutoff; includes neighborhoods/hamlets, not independent municipal-register completeness. Source can omit buildings or include detections; no invented replacement buildings for unmapped named points. Native footprint cutoff12m2 and below-ground exclusions retained.'};(out/'data-audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps({k:v for k,v in report.items() if k not in ['anchors','settlements_without_mapped_parts_in_surrounding_10km_square']}));print('Settlement anchors without nearby mapped parts:',len(no_nearby))
