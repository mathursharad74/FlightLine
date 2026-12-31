"""Resolve missing locator heights from measured DEM; never assume sea level."""
from common import *
import math,functools
a,cfg=arguments();w=a.workspace
sys.path.insert(0,str(PROJECT/'Tools/CityPython'))
import numpy as np
j=read(w/'SourceAssets/AirportInfrastructure/enriched-index.json');tiles={}
for root in (w/'SceneryRuntime/Northeast',w/'SceneryRuntime/RegionalCities/Ground'):
 for t in read(root/'index.json')['tiles']:tiles[tuple(t['key'])]=(root,t)
@functools.lru_cache(maxsize=24)
def load(k):return np.fromfile(tiles[k][0]/tiles[k][1]['file'],dtype='<f4').reshape(451,451)
resolved=[];missing=[]
for airport in j['airports']:
 if airport['published_elevation_m'] is not None:continue
 lon,lat=airport['lon'],airport['lat'];k=(math.floor(lon*8),math.floor(lat*8))
 if k not in tiles:missing.append(airport['ident']);continue
 x=(lon-k[0]/8)*3600;y=(lat-k[1]/8)*3600;ix=min(449,int(x));iy=min(449,int(y));q=load(k)[iy:iy+2,ix:ix+2];u=x-ix;v=y-iy
 if not np.isfinite(q).all():missing.append(airport['ident']);continue
 airport['terrain_elevation_m']=float(q[0,0]*(1-u)*(1-v)+q[0,1]*u*(1-v)+q[1,0]*(1-u)*v+q[1,1]*u*v)
 airport['elevation_source']={'method':'Measured terrain at airport reference point; not a published airport elevation','tile':list(k),'sha256':tiles[k][1]['sha256'],'vertical_datum':tiles[k][1].get('vertical_datum','NAVD88')};resolved.append(airport['ident'])
j['terrain_resolved_elevations']=resolved;j['unresolved_elevations']=missing
write(w/'SceneryRuntime/Airports/index.json',j)
result(w,'airport_heights',resolved=len(resolved),unresolved=missing,index_sha256=sha(w/'SceneryRuntime/Airports/index.json'))
assert not missing,'Airport locator elevations unresolved; inspect source/DEM rather than assuming zero'
