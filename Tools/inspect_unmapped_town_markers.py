from pathlib import Path
import json,math,sys
r=Path(__file__).resolve().parents[1];sys.path.insert(0,str(r/'Tools/CityPython'));sys.path.insert(0,str(r/'FdmRuntime'));import numpy as np,geography
idx=json.loads((r/'SceneryRuntime/RegionalCities/index.json').read_text(encoding='utf-8'));missing=json.loads((r/'Saved/Validation/AllTowns-20261215/geometry-audit.json').read_text(encoding='utf-8'))['no_nearby'];pts=np.array([[(t['key'][0]+.5)*2000,(t['key'][1]+.5)*2000] for t in idx['tiles']]);cs={c['geoname_id']:c for c in idx['cities']}
for row in missing:
 c=cs[row['id']];ds=np.sum((pts-[c['east_m'],c['north_m']])**2,axis=1);i=int(np.argmin(ds));lat,lon=geography.unproject(*pts[i]);print(json.dumps({'name':c['ascii'],'id':c['geoname_id'],'lat':c['lat'],'lon':c['lon'],'feature':c.get('feature_code'),'population':c['population_source_estimate'],'nearest_tile_m':math.sqrt(ds[i]),'nearest_tile_latlon':[lat,lon]},ensure_ascii=True))
