from pathlib import Path
import urllib.request,urllib.parse,json,hashlib
R=Path.cwd();O=R/'SourceAssets/CoastalSurfaces';O.mkdir(exist_ok=True)
base='https://services1.arcgis.com/hGdibHYSPO59RG1h/arcgis/rest/services/DEP_Wetlands/FeatureServer/1';q=json.load(urllib.request.urlopen(base+'?f=pjson'));print('FIELDS',[f['name'] for f in q['fields']]);(O/'service.json').write_text(json.dumps(q,indent=2),encoding='utf-8')
where='WETCODE IN (3,6,10,17,19)';url=base+'/query?'+urllib.parse.urlencode({'f':'json','where':where,'returnIdsOnly':'true'});d=json.load(urllib.request.urlopen(url));ids=sorted(d['objectIds']);print('COAST_FEATURES',len(ids),flush=True)
for offset in range(0,len(ids),200):
 p=O/f'polygons-{offset//200:03d}.geojson'
 if p.exists():continue
 url=base+'/query?'+urllib.parse.urlencode({'f':'geojson','objectIds':','.join(map(str,ids[offset:offset+200])),'outFields':'OBJECTID,WETCODE,IT_VALDESC,SOURCE_SCALE','outSR':4326,'returnGeometry':'true'})
 b=urllib.request.urlopen(url,timeout=120).read();j=json.loads(b);assert len(j['features'])==len(ids[offset:offset+200]);p.write_bytes(b);print('PAGE',offset,len(b),flush=True)
i=json.load(urllib.request.urlopen('https://www.arcgis.com/sharing/rest/content/items/d61fe64bd5824eb3a678294e419a2597?f=json'))
manifest=dict(schema=1,source_url=base,reference_url='https://www.mass.gov/info-details/massgis-data-massdep-wetlands-2005',retrieved='2026-12-18',where=where,object_ids=ids,item=i,files={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in O.glob('polygons-*.geojson')},scope='Historical MassDEP Wetlands2005 mapped classes, planning/photo-interpretation; not current surveyed tidal or boulder positions')
(O/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8');print('ACQUIRED',len(ids),flush=True)
