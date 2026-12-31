"""Actual compiled JSBSim atmosphere/flap integration checks, no fabricated motion.

Weather sources: official JSBSim v1.3.1 FGWinds/FGStandardAtmosphere source and
local compiled property catalog. Aircraft response remains a 170B approximation.
"""
import json,math,sys
from backend import Aircraft,DT,ROOT,FT
checks=[]
def check(name,ok,value,expected):checks.append({'name':name,'passed':bool(ok),'measured':value,'expected':expected})
def advance(a,seconds):
 for _ in range(round(seconds/DT)):a.step()
 return a.state()

for direction,sign in [(0,-1),(180,1),(90,-1),(270,1)]:
 a=Aircraft('c170b');a.reset({'heading':0,'wind_speed_kts':20,'wind_from_deg':direction});first=advance(a,DT);s=advance(a,2-DT)
 axis='north' if direction in (0,180) else 'east';v=s['total_wind_'+axis+'_mps']
 check(f'Meteorological wind FROM {direction} vector',abs(v-sign*20*.5144444444)<.001,v,'20 knots toward opposite direction in NED')
 check(f'Wind reset preserves initial target IAS {direction}',abs(first['ias']-95)<.1,first['ias'],'95 ±0.1 knots at first integration step; extraIC engine spin-up can cause short transient')
 if axis=='east':check(f'Crosswind ground drift {direction}',s['x']*sign>15,s['x'],'ground position drifts with airflow without camera changes')
 elif direction==0:head=s['groundspeed']
 else:tail=s['groundspeed']
check('Headwind versus tailwind groundspeed',tail-head>19,tail-head,'20knot opposed winds produce about20.58m/s ground-speed difference')

a=Aircraft('c170b');a.reset({'heading':0,'wind_speed_kts':0,'gust_kts':15,'wind_from_deg':0})
gust=[]
for _ in range(round(14/DT)):
 a.step();gust.append(a.state()['total_wind_north_mps'])
check('Cosine gust has physical airflow',min(gust)<-7,min(gust),'additional15kt gust reaches7.72m/s')
check('Cosine gust bounded magnitude',max(abs(v) for v in gust)<15*.5144444444+.01,max(abs(v) for v in gust),'does not exceed configured15kt gust')
check('Cosine gust completes and returns calm',max(abs(v) for v in gust[-120:])<.001,max(abs(v) for v in gust[-120:]),'zero residual after7second profile ends')

def turbulent_trace(intensity):
 a=Aircraft('c170b');a.reset({'turbulence_norm':intensity,'wind_speed_kts':10,'wind_from_deg':270})
 values=[]
 for _ in range(1200):
  a.step();values.append([a.f['atmosphere/turb-'+axis+'-fps'] for axis in ('north','east','down')])
 return a,values
calm,zero=turbulent_trace(0);turb,trace=turbulent_trace(.5);again,repeat=turbulent_trace(.5)
zero_max=max(abs(v) for row in zero for v in row);energy=math.sqrt(sum(v*v for row in trace for v in row)/(len(trace)*3))
check('Zero turbulence is disabled',zero_max==0,zero_max,'zero atmospheric perturbation')
check('Dryden turbulence produces disturbances',energy>.1,energy,'nonzero stochastic airflow from compiledJSBSim')
diff=max(abs(a-b) for r,s in zip(trace,repeat) for a,b in zip(r,s))
check('Fixed atmosphere seed is reproducible',diff<1e-8,diff,'repeatable10second sampled turbulence trace')
check('Turbulence integrates finite state',turb.state()['error']=='',turb.state()['error'],'actualsixDOF state staysfinite')

densities={}
for name,temp,pressure in [('standard',15,1013.25),('hot',40,1013.25),('cold',-20,1013.25),('low_pressure',15,900)]:
 a=Aircraft('c170b');a.reset({'temp_c':temp,'qnh_hpa':pressure});s=advance(a,.1)
 densities[name]=s['density_kg_m3']
 check('Sea level temperature setting '+name,abs(a.f['atmosphere/T-sl-R']/1.8-273.15-temp)<.01,a.f['atmosphere/T-sl-R']/1.8-273.15,f'{temp} Celsius')
 check('QNH pressure setting '+name,abs(a.f['atmosphere/P-sl-psf']*47.88025898/100-pressure)<.01,a.f['atmosphere/P-sl-psf']*47.88025898/100,f'{pressure} hPa')
check('Hot day lowers density',densities['hot']<densities['standard'],densities,'samealtitude hot<cold density')
check('Cold day increases density',densities['cold']>densities['standard'],densities,'cold>standard density')
check('Lower QNH lowers density',densities['low_pressure']<densities['standard'],densities,'lowerpressure decreasesdensity')

a=Aircraft('c170b');a.controls({'wind_speed_kts':17,'wind_from_deg':245,'temp_c':31,'qnh_hpa':975,'turbulence_norm':.3,'gust_kts':5})
before=dict(a.weather);a.reset({'y':900})
check('Weather persists across reset',a.weather==before,a.weather,'same six settings unless explicitly replaced')
for key in before:
 try:a.controls({key:float('nan')});accepted=False
 except ValueError:accepted=True
 check('Reject nonfinite weather '+key,accepted,key,'NaN rejected')
check('Invalid weather preserves valid configuration',a.weather==before,a.weather,'atomic settings validation')
a.controls({'wind_speed_kts':1000,'turbulence_norm':-1,'qnh_hpa':500})
check('Weather values clamp to supported bounds',a.weather['wind_speed_kts']==50 and a.weather['turbulence_norm']==0 and a.weather['qnh_hpa']==850,a.weather,'50knots /0turbulence /850hPa')

a=Aircraft('c170b');a.reset({'mode':'runway','terrain_elevation_m':250,'y':252.05});a.controls({'brake':1,'throttle':0});s=advance(a,20)
check('Terrain height enters ground-contact model',s['on_ground'] and 250<s['y']<253,[s['on_ground'],s['y'],s['terrain_elevation_m']],'taildragger settles above measured250m terrain')
a.controls({'terrain_elevation_m':251})
check('Runtime terrain updates solver height',abs(a.f['position/terrain-elevation-asl-ft']*FT-251)<1e-6,a.f['position/terrain-elevation-asl-ft']*FT,'251m sourcebacked groundelevation')

flap_rows=[]
for degrees in [0,10,20,30,40]:
 a=Aircraft('c170b');a.controls({'flaps':degrees/40});s=advance(a,6)
 check(f'Flap actuator reaches {degrees} degrees',abs(s['flap_degrees']-degrees)<.01,s['flap_degrees'],f'{degrees} degrees')
 f=a.f
 # Reapply common ICs while the real actuator advances, then evaluate at a fixed
 # alpha/airspeed. Compare actual coefficient forces divided by qbar-area.
 f['ic/h-sl-ft']=5000;f['ic/vc-kts']=70;f['ic/alpha-deg']=4;f['ic/gamma-deg']=0
 f['fcs/elevator-cmd-norm']=0;f['fcs/pitch-trim-cmd-norm']=0
 for _ in range(601):f.run_ic();f.run()
 q=f['aero/qbar-area'];chord=f['metrics/cbarw-ft']
 flap_rows.append({'degrees':degrees,'delta_CL':f['aero/coefficient/CLDf']/q,
  'delta_CD':f['aero/coefficient/CDDf']/q,'delta_Cm':f['aero/coefficient/CmDf']/(q*chord)})
check('Flaps increase lift at every detent',all(b['delta_CL']>a['delta_CL'] for a,b in zip(flap_rows,flap_rows[1:])),flap_rows,'higher flap lift increments0/10/20/30/40')
check('Flaps increase drag at every detent',all(b['delta_CD']>a['delta_CD'] for a,b in zip(flap_rows,flap_rows[1:])),flap_rows,'higher flapdrag increments0/10/20/30/40')
check('Flaps produce nose-down pitching increment',all(r['delta_Cm']<0 for r in flap_rows[1:]),flap_rows,'negative flap pitching moment for nonzero flaps')
report={'engine':'JSBSim1.3.1 compiledC++','scope':'Actual atmosphere and aerodynamic response. No certified170B transient matching; actuator timing is inherited proxy. QNH and temperature are simulator settings, not downloadedweather.',
 'sources':['https://github.com/JSBSim-Team/jsbsim/blob/v1.3.1/src/models/atmosphere/FGWinds.h','https://github.com/JSBSim-Team/jsbsim/blob/v1.3.1/src/models/atmosphere/FGStandardAtmosphere.cpp'],
 'gust':'Additional wind component, first at5s and every20s;2s rise/2s steady/3s fall in trueNED direction',
 'turbulence':'Tustin Dryden type4, intensityscaled20ft wind and severity; fixed170145 atmosphere seed',
 'checks':checks,'flap_force_sweep':flap_rows,'passed':sum(c['passed'] for c in checks),'total':len(checks)}
(ROOT/'weather-validation-results.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2));sys.exit(0 if all(c['passed'] for c in checks) else 1)
