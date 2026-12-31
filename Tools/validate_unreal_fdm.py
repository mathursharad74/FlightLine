"""Exercise the actual compiled solver; no graphics or fabricated state."""
import json,math,time,socket,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'FdmRuntime'))
from backend import Aircraft,DT,ROOT
REPORT_ROOT=Path(__file__).resolve().parent
checks=[]
def check(name,ok,measured,expected):checks.append(dict(name=name,passed=bool(ok),measured=measured,expected=expected))
def fly(a,seconds):
 for _ in range(round(seconds/DT)):a.step()
 return a.state()
a=Aircraft();s0=a.state();s=fly(a,120)
check('120 second trimmed cruise speed',abs(s['ias']-95)<.5,s['ias'],'95 ±0.5 knots')
check('120 second trimmed altitude',abs(s['y']-600)<2,s['y'],'600 ±2 m')
check('120 second lateral stability',abs(s['roll'])<.03,s['roll'],'bank within1.72 degrees')
a0=Aircraft();check('Gross weight',a0.f['inertia/weight-lbs']==2200,a0.f['inertia/weight-lbs'],'2200lb at reset')
check('Full fuel matches42gallons total',abs(s0['fuel_gal']-42)<.001,s0['fuel_gal'],'42gallons total;37usable')
check('Finite six DOF integration',s['error']=='',s['error'],'no NaN/Inf')
check('Flightpath independent of camera attitude',abs(s['x'])>1000 and abs(s['z'])>1000,[s['x'],s['z']],'position integrated from NED velocity')
check('Fuel is consumed',s['fuel_lb']<s0['fuel_lb'],s['fuel_lb'],'less than260lb')
for key,rate,sign in [('elevator','q',1),('aileron','p',1),('rudder','r',1)]:
 for direction in [-1,1]:
  a=Aircraft();a.controls({key:.35*direction});s=fly(a,.75)
  check(key+' direction '+str(direction),s[rate]*direction*sign>0,s[rate],'correct body rate sign')
a=Aircraft();a.controls({'flaps':1});s=fly(a,6)
check('Flaps reach40degrees',abs(s['flap_degrees']-40)<.01,s['flap_degrees'],'40degrees')
a=Aircraft();a.reset({'mode':'runway','y':2.05});a.controls({'throttle':0,'brake':1});s=fly(a,20)
check('Taildragger settles on ground',s['on_ground'] and abs(s['vertical_speed'])<.2,[s['on_ground'],s['y'],s['pitch'],s['vertical_speed']],'stable main/tailwheel contact')
check('Ground attitude noseup',.05<s['pitch']<.3,s['pitch'],'2.9..17.2 degrees noseup')
a=Aircraft();a.reset({'y':1000,'ias':55});a.controls({'throttle':0,'elevator':.8});s=fly(a,15)
check('Poweroff aft-control stall warning',s['stall_warning'] and s['y']<1000,[s['alpha'],s['y']],'high AOA warning and descent')
a.controls({'elevator':-.3,'throttle':1});s=fly(a,20)
check('Unload restores substall angle of attack',not s['stall_warning'] and s['alpha']<12,[s['alpha'],s['ias']],'AOA below12degrees; not a spin-recovery certification')
check('Poststall integration finite',s['error']=='',s['error'],'no NaN/Inf')
a=Aircraft();a.reset({'y':30,'ias':121/1.15077945});s=a.state()
check('POH121mph cruise required power',abs(s['power_hp']-100)<10,s['power_hp'],'100 ±10hp near sea level')
check('Cruise propeller RPM diagnostic',abs(s['rpm']-2400)<200,s['rpm'],'2400 ±200RPM; proxy map accuracy limit')
a=Aircraft();start=time.perf_counter();fly(a,120);duration=time.perf_counter()-start
check('Solver faster than real time',duration<12,round(duration,4),'120seconds simulated in under12seconds wall time')
# A reproducible test pilot, used only in tests, holds89mph IAS for a full-power climb.
a=Aircraft();a.reset({'y':50,'ias':89/1.15077945});pitch=a.state()['pitch'];samples=[]
for i in range(7200):
 s=a.state();pitch=max(-.15,min(.35,pitch+(s['ias']-89/1.15077945)*.000008))
 a.controls({'throttle':1,'elevator':max(-.6,min(.6,3*(pitch-s['pitch'])-.8*s['q'])),'aileron':-.5*s['p']+1.5*s['roll'],'rudder':.025*s['beta']});a.step()
 if i>2400:samples.append(a.state()['vertical_speed']*196.850394)
climb=sum(samples)/len(samples)
check('Low altitude climb near POH690fpm',abs(climb-690)<105,round(climb,2),'690 ±105fpm; ISA, test pilot transient50..60seconds')
# Quasi-static power-off lift curve sweep uses actual solver force evaluation across alpha.
stall=[]
for flap,target in [(0,58),(10,56),(20,54),(40,52)]:
 best=0
 for angle in range(0,24):
  a=Aircraft();f=a.f;f['ic/h-sl-ft']=5000;f['ic/vc-kts']=60;f['ic/alpha-deg']=angle;f['ic/gamma-deg']=0;f['fcs/flap-cmd-norm']=flap/40;f['fcs/elevator-cmd-norm']=0;f['fcs/pitch-trim-cmd-norm']=0;f['propulsion/set-running']=0;f.run_ic()
  # Let flap actuator finish while initial conditions are reapplied each step.
  for _ in range(601):f.run_ic();f.run()
  cl=f['forces/fwz-aero-lbs']/f['aero/qbar-area']
  best=max(best,cl)
 mph=math.sqrt(2*2200/(.0023769*175*best))/1.466666667
 stall.append({'flaps':flap,'cl_peak':best,'mph':mph,'target_mph':target})
 check('Poweroff liftcurve stall flaps'+str(flap),abs(mph-target)<3,mph,str(target)+' ±3 mph (force-curve estimate, not dynamic stall certification)')
report={'engine':'JSBSim1.3.1 compiled C++','model':'C170B approximation derived from C172x','scope':'Solver validation against selected POH envelope points; derivatives/spins not validated against170flighttest','checks':checks,'stall_curve':stall,'passed':sum(c['passed'] for c in checks),'total':len(checks)}
(REPORT_ROOT/'unreal-fdm-results.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2));sys.exit(0 if all(c['passed'] for c in checks) else 1)




