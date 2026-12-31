from pathlib import Path
import urllib.request,urllib.parse,json
r=Path(__file__).resolve().parents[1];o=r/'SourceAssets/RegionalTowns';base='https://datacube.services.geo.ca/stac/api/search?'
for collection in ['hrdem-mosaic-1m','mrdem-30']:
 url=base+urllib.parse.urlencode({'collections':collection,'bbox':'-61.146,47.837,-61.144,47.839','limit':10})
 with urllib.request.urlopen(url,timeout=60) as f:j=json.load(f)
 (o/(collection+'-brion-search.json')).write_text(json.dumps({'query':url,'response':j},indent=2),encoding='utf-8')
 print(collection,len(j.get('features',[])))
 for x in j.get('features',[]):print(x['id'],json.dumps(x.get('assets',{}))[:6000],json.dumps(x.get('properties',{}))[:1200])
