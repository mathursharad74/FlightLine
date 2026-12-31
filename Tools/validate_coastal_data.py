"""Local coastal data integrity, class separation and source-backed rock placement."""
from pathlib import Path
import sys,json,struct,hashlib
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'Tools/CityPython'))
import numpy as np,shapely
from PIL import Image
from pyproj import CRS,Transformer
S=R/'SourceAssets/CoastalSurfaces';O=R/'SceneryRuntime/CoastalSurfaces';d=json.loads((O/'index.json').read_text());m=json.loads((S/'manifest.json').read_text());rockgeom=[]
for name,h in m['files'].items():
 assert hashlib.sha256((S/name).read_bytes()).hexdigest()==h
 for f in json.loads((S/name).read_text())['features']:
  if f['geometry'] and f['properties']['WETCODE']==10:rockgeom.append(shapely.geometry.shape(f['geometry']))
P=Transformer.from_crs(4326,CRS.from_proj4('+proj=aeqd +lat_0=42.35105816666667 +lon_0=-71.01179388888889 +y_0=-800 +ellps=WGS84 +units=m'),always_xy=True);g=shapely.transform(shapely.union_all(rockgeom),P.transform,interleaved=False).buffer(.08);shapely.prepare(g)
pts=sand=rock=0
for t in d['tiles']:
 for name,h in [(t['file'],t['sha256']),(t['rocks'],t['rocks_sha256'])]:assert hashlib.sha256((O/name).read_bytes()).hexdigest()==h
 a=np.asarray(Image.open(O/t['file']));assert a.shape==(2048,2048,4);assert not np.any((a[:,:,0]>0)&(a[:,:,1]>0));assert np.all(a[:,:,2]<=np.maximum(a[:,:,0],a[:,:,1]));sand+=t['sand_pixels'];rock+=t['rock_pixels']
 b=(O/t['rocks']).read_bytes();assert b[:8]==b'FLROCK1\0';n=struct.unpack_from('<I',b,8)[0];assert len(b)==12+n*12 and n<=3000;p=np.frombuffer(b[12:],dtype='<f4').reshape(-1,3);assert np.isfinite(p).all();assert shapely.contains_xy(g,p[:,0],p[:,1]).all();pts+=n
j=dict(passed=True,tiles=len(d['tiles']),decorative_rock_candidates=pts,sand_pixels=sand,rock_pixels=rock,null_geometry_source_features=len(d['source_null_geometry_ids']),source_polygon_placement_checked=True,scope='Local hashes, class coverage channels, finite/capped candidates and source rocky-shore membership; not surveyed boulder positions or tidal validation');out=R/'Saved/Validation/CoastalSurfaces-20261218/data-audit.json';out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(j,indent=2),encoding='utf-8');print(json.dumps(j))
