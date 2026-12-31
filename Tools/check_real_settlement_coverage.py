from pathlib import Path
import sys,json,math
r=Path(__file__).resolve().parents[1];sys.path.insert(0,str(r/'Tools/CityPython'));sys.path.insert(0,str(r/'FdmRuntime'));import shapely,numpy as np,pyarrow.parquet as pq,geography
idx=json.loads((r/'SceneryRuntime/RegionalCities/index.json').read_text(encoding='utf-8'));pts=np.array([[(t['key'][0]+.5)*2000,(t['key'][1]+.5)*2000] for t in idx['tiles']]);qc=shapely.union_all([shapely.from_wkb(x['geometry']) for x in pq.read_table(r/'SourceAssets/RegionalCities/canada-provinces.parquet',columns=['region','geometry']).to_pylist() if x['region']=='CA-QC'])
for name,lat,lon in [('Kawawachikamach village',54.86372,-66.76184),('Waswanipi village',49.69667,-75.96111),('Mistissini village',50.419,-73.86),('Laforge camp',54.17189,-72.60468)]:
 e,n=geography.project(lat,lon);ds=np.sum((pts-[e,n])**2,axis=1);print(name,'inside QC',qc.covers(shapely.Point(lon,lat)),'nearest native tile m',math.sqrt(float(ds.min())))
