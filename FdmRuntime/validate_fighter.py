import sys,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from backend import Aircraft,DT
out={}
G_FPS2=32.174
KNOT_FPS=1.6878098571

def clamp(v,lo,hi):
 return min(hi,max(lo,v))

def energy_height(s):
 return s['alt_ft']+(s['tas']*KNOT_FPS)**2/(2*G_FPS2)

def course(a):
 return math.atan2(a.f['velocities/v-east-fps'],a.f['velocities/v-north-fps'])

def run(a,seconds,**c):
 a.controls(c)
 for _ in range(round(seconds/DT)):
  a.step();s=a.state()
  assert not s['error'],s
 return s
base=Aircraft();s=run(base,60);out['trim60s']=s
assert abs(s['ias']-300)<5 and abs(s['alt_ft']-5000)<100 and abs(s['roll'])<.05
# NASA TM 2018-220108 Tables 1-2: geometry matches the reference; effective
# inertias, CG, flap schedule and FCS do not. Treat the trim as an audit row.
a=Aircraft();a.reset({'ias':231,'y':3048});s=a.state();f=a.f
assert (f['metrics/Sw-sqft'],f['metrics/bw-ft'],f['metrics/cbarw-ft'])==(300,30,11.32)
assert abs(f['velocities/vtrue-fps']-450)<1
out['nasa_reference_trim_comparison']={
 'source':'NASA/TM-2018-220108, Tables 1–2; not the same configuration',
 'nasa':{'alt_ft':10000,'true_fps':450,'alpha_deg':5,'ixx':9496,'iyy':55814,'izz':63100},
 'sim':{'alt_ft':s['alt_ft'],'true_fps':f['velocities/vtrue-fps'],'alpha_deg':s['alpha'],
        'tef_deg':math.degrees(f['fcs/flaperon-mix-rad']),'weight_lb':f['inertia/weight-lbs'],
        **{axis:f[f'inertia/{axis}-slugs_ft2'] for axis in ('ixx','iyy','izz')}}}
for key,field,sign in [('elevator','q',1),('aileron','p',1),('rudder','r',1)]:
 a=Aircraft();s=run(a,1,**{key:.25});out[key]=s[field];assert s[field]*sign>(.001 if key=='rudder' else .005),(key,s[field])
a=Aircraft();idle=run(a,15,throttle=0);a=Aircraft();mil=run(a,15,throttle=.5);a=Aircraft();ab=run(a,15,throttle=1)
out['throttle15s']={k:{p:s[p] for p in ('ias','thrust_lbf','n2_percent','afterburner')} for k,s in [('idle',idle),('military',mil),('afterburner',ab)]}
assert idle['thrust_lbf']<mil['thrust_lbf']<ab['thrust_lbf'] and ab['afterburner']
out['power_energy_height_ft']={k:energy_height(s) for k,s in [('idle',idle),('military',mil),('afterburner',ab)]}
assert energy_height(idle)<energy_height(mil)<energy_height(ab)

# Opposite roll inputs must not invent a signed symmetric lift/drag term.
# Clean TEF=0, while the 200-knot schedule deploys TEF in both directions.
out['flaperon_mirror']={}
for speed in (200,300):
 rows=[]
 for cmd in (-.7,0,.7):
  a=Aircraft();a.reset({'ias':speed,'y':3048});start=a.state()
  s=run(a,.4,aileron=cmd)
  rows.append({'command':cmd,'roll_rate_deg_s':math.degrees(s['p']),
               'ias_delta':s['ias']-start['ias'],'g_load':s['g_load'],
               'symmetric_flap_deg':math.degrees(a.f['fcs/flaperon-mix-rad']),
               'flap_drag_lbf':a.f['aero/coefficient/CDDflaps']})
 left,neutral,right=rows
 assert left['roll_rate_deg_s']<-20 and right['roll_rate_deg_s']>20
 assert abs(left['ias_delta']-right['ias_delta'])<.1
 assert abs(left['g_load']-right['g_load'])<.05
 assert abs(left['symmetric_flap_deg']-right['symmetric_flap_deg'])<.03
 if speed==300:
  assert max(abs(row['flap_drag_lbf']) for row in rows)<1
 else:
  assert 19.9<neutral['symmetric_flap_deg']<20.1 and neutral['flap_drag_lbf']>0
  assert min(left['symmetric_flap_deg'],right['symmetric_flap_deg'])>0
 out['flaperon_mirror'][speed]=rows

# Verify the complete actuator and force chain, including game quarter steps.
out['speedbrake_detents']={}
for gear,scale in ((0,1),(1,43/60)):
 rows=[]
 for command in (0,.25,.5,.75,1):
  a=Aircraft();s=run(a,6,gear=gear,speedbrake=command,throttle=.24)
  assert abs(s['speedbrake_position']-command*scale)<.002
  rows.append({'command':command,'actual':s['speedbrake_position'],
               'ias_kts':s['ias'],'energy_height_ft':energy_height(s)})
 assert rows[-1]['ias_kts']+5<rows[0]['ias_kts']
 out['speedbrake_detents'][gear]=rows

# A test-only controller commands a banked turn through the normal stick path.
# Expected rate uses true airspeed and measured bank, not indicated airspeed.
a=Aircraft();integral=0;turn=[]
for frame in range(round(8/DT)):
 if frame%6==0:
  s=a.state();bank=-s['roll'];alt_err=5000-s['alt_ft']
  roll=clamp(1.7*(math.radians(55)-bank)-.28*s['p'],-.6,.6)
  target_g=(1+clamp(alt_err*.0006-s['vertical_speed']*.025,-.3,.4))/max(.55,math.cos(bank))
  g_err=target_g-s['g_load'];integral=clamp(integral+.16*g_err*.05,-.15,.45)
  a.controls({'aileron':roll,'elevator':clamp(integral+.25*g_err,-.4,.8),
              'throttle':clamp(.28+.005*(300-s['ias']),.05,.5)})
 a.step()
 if frame in (round(4/DT)-1,round(8/DT)-1):
  s=a.state();assert not s['error'];turn.append((s,course(a)))
(start,c0),(end,c1)=turn
bank=-(start['roll']+end['roll'])/2
tas=(start['tas']+end['tas'])/2
rate=math.degrees(math.atan2(math.sin(c1-c0),math.cos(c1-c0)))/(end['time']-start['time'])
expected=math.degrees(G_FPS2*math.tan(bank)/(tas*KNOT_FPS))
out['bank_turn']={'bank_deg':math.degrees(bank),'course_rate_deg_s':rate,'ideal_rate_deg_s':expected,
                 'load_factor':end['g_load'],'ideal_level_load_factor':1/math.cos(bank),
                 'ias_kts':end['ias'],'tas_kts':tas,'altitude_delta_ft':end['alt_ft']-start['alt_ft']}
assert 50<math.degrees(bank)<60 and 1.4<end['g_load']<2.1
assert abs(rate-expected)<.25*expected and abs(end['alt_ft']-start['alt_ft'])<80

# Exercise the upstream load response and alpha scheduler without changing its
# gains or implying a full-envelope match to NASA's high-alpha configuration.
a=Aircraft();a.reset({'ias':600,'y':3048});a.controls({'elevator':1,'throttle':.5});peak_g=0
for _ in range(round(4/DT)):
 a.step();s=a.state();assert not s['error'];peak_g=max(peak_g,s['g_load'])
assert 7<peak_g<10
a=Aircraft();a.reset({'ias':210,'y':3048});a.f['ic/alpha-deg']=30;a.f.run_ic()
alpha0=a.state()['alpha'];s=run(a,.3,elevator=1,throttle=.3)
lef_target=math.degrees(a.f['fcs/lef-pos-rad']);lef_actual=math.degrees(a.f['fcs/lef-actual-rad'])
assert 0<lef_actual<lef_target-10 and abs(lef_actual-s['flap_degrees'])<1e-6
later=run(a,2.7)
assert abs(alpha0-30)<.05 and s['q']<0 and s['alpha']<alpha0-3
assert later['alpha']<23 and later['flap_degrees']>20
out['load_and_alpha']={'peak_g_600_kias':peak_g,'initial_alpha_deg':alpha0,'alpha_0p3_sec_deg':s['alpha'],
                      'lef_target_0p3_sec_deg':lef_target,'lef_actual_0p3_sec_deg':lef_actual,
                      'alpha_3_sec_deg':later['alpha'],'lef_3_sec_deg':later['flap_degrees']}
a=Aircraft();s=run(a,15,gear=1,speedbrake=1);out['gear_brake']=s;assert s['gear_position']>.99 and .71<s['speedbrake_position']<.72
s=run(a,15,gear=0,speedbrake=0);assert s['gear_position']<.01 and s['speedbrake_position']<.01
for w in ({'wind_speed_kts':25,'wind_from_deg':270,'gust_kts':10,'turbulence_norm':.3},{'temp_c':-20,'qnh_hpa':990}):
 a=Aircraft();a.reset(w);run(a,30)
a=Aircraft();s=run(a,2,speedbrake=1);assert s['speedbrake_position']>.99
for invalid in (float('nan'),float('inf')):
 a=Aircraft()
 try:a.controls({'throttle':invalid});raise AssertionError('nonfinite accepted')
 except ValueError:pass
a=Aircraft();a.reset({'mode':'runway'});s=run(a,8,brake=1,throttle=0);out['runway']=s;assert s['on_ground'] and abs(s['vertical_speed'])<1
legacy=Aircraft('c170b');assert legacy.state()['ias']>90
out['passed']=True;out['scope']='Offline control, trim, energy, turn, load, high-alpha response, engine, gear and weather regression; comparison to ideal turn mechanics, not flight-test validation.'
p=Path(__file__).resolve().parents[1]/'Saved/Validation/fighter-fdm.json';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(out,indent=2));print('PASS fighter regression',p)


