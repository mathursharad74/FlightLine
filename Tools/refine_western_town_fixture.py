from pathlib import Path
import json
r=Path(__file__).resolve().parents[1];d=json.loads((r/'SourceAssets/RegionalCities/city-inventory.json').read_text(encoding='utf-8'));print(json.dumps([x for x in d['cities'] if x['jurisdiction']=='NY' and x['ascii']=='Wellsville'],ensure_ascii=True));p=r/'SourceAssets/RegionalTowns/acceptance-cases.json';j=json.loads(p.read_text(encoding='utf-8'));w=[x for x in d['cities'] if x['jurisdiction']=='NY' and x['ascii']=='Wellsville' and x['lon']< -77]
if w:
 c=max(w,key=lambda x:x['population_source_estimate']);a=next(x for x in j['cases'] if x['label']=='NY-Wellsville');a.update(id=c['geoname_id'],lat=c['lat'],lon=c['lon']);p.write_text(json.dumps(j,indent=2,ensure_ascii=False),encoding='utf-8')
