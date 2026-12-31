"""Calm-air neutral command regression using the actual compiled JSBSim backend."""
from pathlib import Path
import contextlib,io,json,math,sys,hashlib
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'FdmRuntime'))
import backend
rows=[]
with contextlib.redirect_stdout(io.StringIO()):
 for heading in (0,90,270):
  a=backend.Aircraft('f16');a.reset(dict(y=1524,ias=300,heading=heading,wind_speed_kts=0,gust_kts=0,turbulence_norm=0));start=a.state()['roll'];peak=0
  a.controls(dict(aileron=0,rudder=0,elevator=0,trim=a.trim,throttle=a.throttle,gear=0,speedbrake=0,wind_speed_kts=0,gust_kts=0,turbulence_norm=0))
  for _ in range(7200):
   a.step();peak=max(peak,abs(a.state()['roll']-start))
  s=a.state();delta=math.degrees(s['roll']-start)
  assert abs(delta)<.01 and math.degrees(peak)<.01 and abs(s['p'])<1e-4,(heading,delta,s['p'])
  rows.append(dict(heading=heading,seconds=60,start_bank_deg=math.degrees(start),end_bank_deg=math.degrees(s['roll']),bank_change_deg=delta,peak_change_deg=math.degrees(peak),roll_rate_rad_sec=s['p'],rig_aileron=a.rig_aileron,rig_rudder=a.rig_rudder))
out=R/'Saved/Validation/LightingMapInput-20261217/neutral-physics-baseline.json'
out.write_text(json.dumps(dict(passed=True,backend_sha256=hashlib.sha256((R/'FdmRuntime/backend.py').read_bytes()).hexdigest(),scope='Calm deterministic60second neutral-axis tests; no forced leveling or changed aircraft coefficients; not a test of arbitrary weather or operator deflections',cases=rows),indent=2)+'\n')
print(json.dumps(dict(passed=True,cases=rows)),flush=True)
