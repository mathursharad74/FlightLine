"""Controlled clean-aircraft acceleration using the actual packaged flight solver."""
from pathlib import Path
import sys,json,math,hashlib
R=Path(__file__).resolve().parents[1];P=R/'WindowsBuild-VR-Candidate/Flightline/FdmRuntime';sys.path.insert(0,str(P));from backend import Aircraft,DT
O=R/'Saved/Validation/F16SupersonicCalibration-20261218';results=[]
def clamp(x,a,b):return min(b,max(a,x))
for altitude in [5000,30000]:
 a=Aircraft();a.reset({'ias':300,'y':altitude*.3048});initial=a.state();integral=0;rows=[];crossing=None
 for i in range(round(240/DT)):
  if i%6==0:
   s=a.state();vz=a.f['velocities/h-dot-fps'];target_g=1+clamp((altitude-s['alt_ft'])*.0006-vz*.025,-.35,.35);error=target_g-s['g_load'];integral=clamp(integral+.16*error*.05,-.4,.4)
   a.controls({'throttle':1,'elevator':clamp(integral+.25*error-.12*s['q'],-.6,.6),'aileron':clamp(1.7*s['roll']-.28*s['p'],-.5,.5),'gear':0,'speedbrake':0,'flaps':0,'flaps_manual':True})
  a.step()
  if i%120==119:
   s=a.state();assert not s['error'] and all(math.isfinite(s[k]) for k in ['mach','alt_ft','tas','ias','g_load']);row={k:s[k] for k in ['time','mach','ias','tas','alt_ft','afterburner','thrust_lbf','n2_percent','gear_position','speedbrake_position']};rows.append(row)
   if s['mach']>1 and crossing is None:crossing=row
 results.append(dict(start_alt_ft=altitude,initial_mach=initial['mach'],mach1_crossing=crossing,final=rows[-1],max_altitude_error_ft=max(abs(x['alt_ft']-altitude) for x in rows),samples=rows))
 print('ALT',altitude,'CROSS',crossing,'FINAL',rows[-1],flush=True)
j=dict(source='Exact installed packaged backend/model',backend_sha256=hashlib.sha256((P/'backend.py').read_bytes()).hexdigest(),model_sha256=hashlib.sha256((P/'models/aircraft/f16/f16.xml').read_bytes()).hexdigest(),test_controller='Test-only altitude/load hold through normal elevator path; no forces or velocities overwritten',runs=results,passed=all(x['mach1_crossing'] is not None and x['max_altitude_error_ft']<500 for x in results));(O/'supersonic-results.json').write_text(json.dumps(j,indent=2)+'\n',encoding='utf-8');assert j['passed']
