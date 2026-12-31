"""Actual JSBSim actuator/aircraft regression for independent gear/flap/brake commands."""
from pathlib import Path
import sys,json,hashlib,math
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'FdmRuntime'))
from backend import Aircraft,DT
out=R/'Saved/Validation/GearFlaps-20261218';out.mkdir(exist_ok=True);rows=[]
def step(a,seconds):
 for _ in range(round(seconds/DT)):a.step()
 s=a.state();assert not s['error'];return s
for target in (0,.25,.5,.75,1):
 a=Aircraft();a.reset(dict(ias=190));a.controls(dict(flaps_manual=True,flaps=0,gear=0,speedbrake=0));step(a,3)
 a.controls(dict(flaps_manual=True,flaps=target,gear=0,speedbrake=0));s=step(a,3)
 actual=s['flap_degrees'];assert abs(actual-target*20)<.06,(target,actual,s['ias'])
 assert a.f['fcs/speedbrake-cmd-norm']==0 and a.f['gear/gear-cmd-norm']==0
 assert math.isfinite(s['lef_degrees']);assert abs(s['left_aileron_deg']-s['right_aileron_deg'])<2
 rows.append(dict(command=target,actual_tef_deg=actual,automatic_lef_deg=s['lef_degrees'],ias=s['ias']))
a=Aircraft();a.reset(dict(ias=190));s=step(a,3);assert not s['flaps_manual'] and s['flap_degrees']>19
a.controls(dict(flaps_manual=True,flaps=0));s=step(a,3);assert abs(s['flap_degrees'])<.06
a.reset(dict(ias=300));a.controls(dict(flaps_manual=True,flaps=1,gear=0,speedbrake=0));s=step(a,3);assert s['ias']>250 and abs(s['flap_degrees'])<.06
a.controls(dict(gear=1));s=step(a,6);assert s['gear_position']>.99
a.controls(dict(gear=0,flaps_manual=True,flaps=0,speedbrake=1));s=step(a,6);assert s['gear_position']<.01 and s['speedbrake_position']>.95 and abs(s['flap_degrees'])<.06
a.reset({});assert not a.state()['flaps_manual']
files={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [R/'FdmRuntime/backend.py',R/'FdmRuntime/models/aircraft/f16/f16.xml']}
report=dict(passed=True,engine='Actual JSBSim1.3.1',flap_cases=rows,automatic_schedule_preserved=True,high_speed_extension_inhibited=True,gear_travel_checked=True,speedbrake_independent=True,reset_returns_auto=True,files=files,scope='Actuator/command regression; not full-envelope validation of manual flap assistance')
(out/'fdm-results.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(report),flush=True)
