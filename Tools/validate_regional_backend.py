"""Exercise actual compiled JSBSim with geographic starts; PROJ is test-only."""
import sys,json,math,contextlib
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'FdmRuntime'));import backend,geography
from pyproj import CRS,Transformer
P=Transformer.from_crs(4326,CRS.from_proj4(f'+proj=aeqd +lat_0={geography.LAT0} +lon_0={geography.LON0} +ellps=WGS84 +units=m'),always_xy=True)
rows=[]
for name,lat,lon in [('Boston',42.364,-71.009),('Washington',44.225,-71.36),('Mansfield',44.5,-72.88),('Marcy',44.07,-73.99),('Buffalo',42.8864,-78.8784)]:
 a=backend.Aircraft('f16');e,n=P.transform(lon,lat);n-=800;a.reset({'coordinate_mode':'wgs84-aeqd-navd88-v1','x':e,'z':-n,'y':2600,'heading':45,'ias':300,'terrain_elevation_m':300,'reset_id':7})
 start=a.state();assert abs(start['geodetic_latitude_deg']-lat)<1e-8 and abs(start['geodetic_longitude_deg']-lon)<1e-8
 assert start['last_reset_id']==7 and start['coordinate_mode']=='wgs84-aeqd-navd88-v1'
 for _ in range(120):a.step()
 d=a.state();ex,nx=P.transform(d['geodetic_longitude_deg'],d['geodetic_latitude_deg']);delta=math.hypot(ex-d['x'],nx-800+d['z']);assert delta<.01
 assert math.hypot(d['x']-start['x'],d['z']-start['z'])>100 and not d['error'];assert all(math.isfinite(v) for v in d.values() if isinstance(v,(float,int)))
 rows.append({'region':name,'projected_error_m':delta,'distance_flown_m':math.hypot(d['x']-start['x'],d['z']-start['z']),'ready':not d['error']})
a.reset({});assert 'coordinate_mode' not in a.state()
out=R/'Saved/Validation/Northeast-20261215/backend.json';out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps({'cases':rows,'legacy_mode_preserved':True,'runtime_dependency':'pure Python geodesy plus existing compiled JSBSim; pyproj used only as independent test reference'},indent=2));print(json.dumps(rows),flush=True)
