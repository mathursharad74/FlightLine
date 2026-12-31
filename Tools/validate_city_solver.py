"""Exercise packaged solver city resets, generic orthometric mode and legacy compatibility."""
from pathlib import Path
import sys,json,math
r=Path(__file__).resolve().parents[1];rt=r/'WindowsBuild-Cities-Candidate/Flightline/FdmRuntime';sys.path.insert(0,str(rt));from backend import Aircraft
idx=json.loads((rt.parent/'SceneryRuntime/RegionalCities/index.json').read_text(encoding='utf-8'));rows=[]
for jurisdiction in ['MA','NY','VT','CT','RI','NH','QC']:
 c=max((c for c in idx['cities'] if c['jurisdiction']==jurisdiction),key=lambda c:c['population_source_estimate'])
 a=Aircraft('f16');a.reset({'coordinate_mode':'wgs84-aeqd-orthometric-v2','x':c['east_m'],'z':-c['north_m'],'y':2600,'heading':45,'ias':300,'terrain_elevation_m':300,'reset_id':21})
 s=a.state();assert s['last_reset_id']==21 and s['coordinate_mode']=='wgs84-aeqd-orthometric-v2';assert abs(s['geodetic_latitude_deg']-c['lat'])<1e-8 and abs(s['geodetic_longitude_deg']-c['lon'])<1e-8
 for _ in range(240):a.step()
 t=a.state();distance=math.hypot(t['x']-s['x'],t['z']-s['z']);assert distance>200 and not t['error'] and t['unlimited_fuel'];assert all(math.isfinite(v) for v in t.values() if isinstance(v,(int,float)));rows.append({'jurisdiction':jurisdiction,'city':c['ascii'],'distance_m':distance})
a.reset({'coordinate_mode':'wgs84-aeqd-navd88-v1','x':0,'z':0});assert a.state()['coordinate_mode']=='wgs84-aeqd-navd88-v1';a.reset({});assert 'coordinate_mode' not in a.state()
out=r/'Saved/Validation/MajorCities-20261215/packaged-city-solver.json';out.write_text(json.dumps({'passed':True,'cases':rows,'legacy_modes_preserved':True,'runtime':str(rt)},indent=2),encoding='utf-8');print('Seven jurisdiction solver starts and legacy coordinate modes passed')
