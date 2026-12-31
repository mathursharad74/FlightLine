from pathlib import Path
import sys,json,math
r=Path(__file__).resolve().parents[1];rt=r/'WindowsBuild-Towns-Candidate/Flightline/FdmRuntime';sys.path.insert(0,str(rt));from backend import Aircraft
import geography
reference=json.loads((r/'Saved/Validation/AllTowns-20261215/northern-source-solver.json').read_text(encoding='utf-8'));cases=[]
for q in reference['cases']:
 a=Aircraft('f16');a.reset({'coordinate_mode':'wgs84-aeqd-orthometric-v2','x':q['source_east_m'],'z':-q['source_north_m'],'y':2600,'heading':45,'ias':300,'terrain_elevation_m':300,'reset_id':91});s=a.state();assert abs(s['geodetic_latitude_deg']-q['lat'])<1e-8 and abs(s['geodetic_longitude_deg']-q['lon'])<1e-8
 for _ in range(240):a.step()
 f=a.state();distance=math.hypot(f['x']-s['x'],f['z']-s['z']);assert distance>200 and not f['error'] and f['unlimited_fuel'];cases.append({'lat':q['lat'],'lon':q['lon'],'distance_m':distance})
latitude,longitude=geography.unproject(0,2999200);assert math.isfinite(latitude)
try:geography.unproject(0,2999201)
except ValueError:pass
else:raise AssertionError('Out-of-domain coordinate accepted')
out=r/'Saved/Validation/AllTowns-20261215/northern-packaged-solver.json';out.write_text(json.dumps({'passed':True,'runtime':str(rt),'cases':cases,'domain_boundary_checked':True,'independent_reference':'PROJ values pinned in northern-source-solver.json'},indent=2),encoding='utf-8');print('Packaged northern solver and boundary checks passed')
