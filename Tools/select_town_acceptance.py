from pathlib import Path
import json
r=Path(__file__).resolve().parents[1];inv=json.loads((r/'SourceAssets/RegionalCities/city-inventory.json').read_text(encoding='utf-8'));cases=[]
for code,name in [('MA','Lexington'),('NY','Wellsville'),('VT','Woodstock'),('CT','Kent'),('RI','Foster'),('NH','New London'),('QC','Perce'),('QC','Kuujjuaq')]:
 rows=[c for c in inv['cities'] if c['jurisdiction']==code and c['ascii'].casefold()==name.casefold()];assert rows,(code,name);c=max(rows,key=lambda c:c['population_source_estimate']);cases.append({'label':code+'-'+name.replace(' ',''),'id':c['geoname_id'],'name':c['name'],'jurisdiction':code,'lat':c['lat'],'lon':c['lon']})
p=r/'SourceAssets/RegionalTowns/acceptance-cases.json';p.write_text(json.dumps({'cases':cases},indent=2,ensure_ascii=False),encoding='utf-8');print(json.dumps(cases,ensure_ascii=True))
