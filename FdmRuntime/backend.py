"""Portable JSBSim C++ flight solver, UDP bridge. Aircraft coefficients are an approximation."""
import argparse,json,math,socket,time,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'lib'))
import jsbsim
ROOT=Path(__file__).resolve().parent
DT=1/120
FT=.3048
KNOT_FPS=1.6878098571
WEATHER_DEFAULTS={'wind_speed_kts':0.,'wind_from_deg':0.,'gust_kts':0.,'turbulence_norm':0.,'temp_c':15.,'qnh_hpa':1013.25}
WEATHER_LIMITS={'wind_speed_kts':(0,50),'wind_from_deg':(0,360),'gust_kts':(0,30),'turbulence_norm':(0,1),'temp_c':(-40,45),'qnh_hpa':(850,1100)}
def finite(value,name):
 value=float(value)
 if not math.isfinite(value):raise ValueError(name+' must be finite')
 return value
class Aircraft:
 def __init__(self,aircraft='f16',unlimited_fuel=True):
  if aircraft not in ('f16','c170b'):raise ValueError('unsupported aircraft')
  self.unlimited_fuel=bool(unlimited_fuel);self.aircraft=aircraft;self.fighter=aircraft=='f16';self.weather=dict(WEATHER_DEFAULTS);self.terrain_elevation_m=0.;self.reset({})
 def weather_controls(self,c,force=False):
  proposed=dict(self.weather)
  for key,(lo,hi) in WEATHER_LIMITS.items():
   if key in c:proposed[key]=min(hi,max(lo,finite(c[key],key)))
  proposed['wind_from_deg']%=360
  terrain=self.terrain_elevation_m
  if 'terrain_elevation_m' in c:terrain=min(3000,max(-100,finite(c['terrain_elevation_m'],'terrain_elevation_m')))
  changed=force or proposed!=self.weather
  self.weather=proposed;self.terrain_elevation_m=terrain
  f=self.f
  f['position/terrain-elevation-asl-ft']=terrain/FT
  if not changed:return
  w=self.weather;angle=math.radians(w['wind_from_deg'])
  # Meteorological FROM direction clockwise from true north -> NED flow TO vector.
  f['atmosphere/wind-north-fps']=-w['wind_speed_kts']*KNOT_FPS*math.cos(angle)
  f['atmosphere/wind-east-fps']=-w['wind_speed_kts']*KNOT_FPS*math.sin(angle)
  f['atmosphere/wind-down-fps']=0
  f['atmosphere/delta-T']=(w['temp_c']-15)*1.8
  f['atmosphere/P-sl-psf']=w['qnh_hpa']*100/47.88025898
  intensity=w['turbulence_norm']
  f['atmosphere/turb-type']=4 if intensity else 0
  f['atmosphere/turbulence/milspec/windspeed_at_20ft_AGL-fps']=75*intensity
  f['atmosphere/turbulence/milspec/severity']=max(1,min(6,math.ceil(intensity*6))) if intensity else 0
  if not intensity:
   for axis in ('north','east','down'):f['atmosphere/turb-'+axis+'-fps']=0
  # A change resets a gust instead of leaving an old direction/magnitude active.
  f['atmosphere/cosine-gust/start']=0
  for axis in ('north','east','down'):f['atmosphere/gust-'+axis+'-fps']=0
  f['atmosphere/cosine-gust/startup-duration-sec']=2
  f['atmosphere/cosine-gust/steady-duration-sec']=2
  f['atmosphere/cosine-gust/end-duration-sec']=3
  f['atmosphere/cosine-gust/magnitude-ft_sec']=w['gust_kts']*KNOT_FPS
  f['atmosphere/cosine-gust/frame']=3
  f['atmosphere/cosine-gust/X-velocity-ft_sec']=-math.cos(angle)
  f['atmosphere/cosine-gust/Y-velocity-ft_sec']=-math.sin(angle)
  f['atmosphere/cosine-gust/Z-velocity-ft_sec']=0
  self.next_gust=self.t+5
 def reset(self,c):
  self.f=jsbsim.FGFDMExec(str(ROOT/'models'));self.f.set_debug_level(0)
  if not self.f.load_model(self.aircraft):raise RuntimeError(self.aircraft+' model load failed')
  # Native fuel freeze preserves real tank mass/CG and engine fuel demand.
  self.f['propulsion/fuel_freeze']=int(self.unlimited_fuel)
  self.f.disable_output();self.f.set_dt(DT);self.x=finite(c.get('x',0),'x');self.z=finite(c.get('z',0),'z');self.t=0;self.seq=0
  self.reset_id=int(c.get('reset_id',0));self.ground=c.get('mode','airborne')=='runway';self.origin_lat=42.3509;self.origin_lon=-71.0118
  self.coordinate_mode=c.get('coordinate_mode','legacy');self.regional=self.coordinate_mode in ('wgs84-aeqd-navd88-v1','wgs84-aeqd-orthometric-v2')
  if self.regional:
   import geography
   self.origin_lat,self.origin_lon=geography.unproject(self.x,-self.z)
  f=self.f
  self.weather_controls(c,force=True)
  f['atmosphere/turb-type']=0
  f['atmosphere/randomseed']=170145
  init={'ic/lat-geod-deg':self.origin_lat,'ic/long-gc-deg':self.origin_lon,'ic/h-sl-ft':finite(c.get('y',self.terrain_elevation_m+(1.8 if self.fighter else 2.05) if self.ground else max(1524 if self.fighter else 600,self.terrain_elevation_m+(1524 if self.fighter else 600))),'y')/FT,'ic/terrain-elevation-ft':self.terrain_elevation_m/FT,'ic/psi-true-deg':finite(c.get('heading',40),'heading'), 'ic/theta-deg':(0 if self.fighter else 9) if self.ground else 3,'ic/vc-kts':0 if self.ground else finite(c.get('ias',300 if self.fighter else 95),'ias'),'ic/roc-fpm':0}
  for p,v in init.items():f[p]=v
  # Establish air-relative trim in calm ICs, then add the selected wind to
  # ground velocity. This avoids coupled IC wind/airspeed setter sign ambiguity.
  f['ic/vw-mag-fps']=0
  f['propulsion/set-running']=-1;f['fcs/mixture-cmd-norm']=1;f['fcs/throttle-cmd-norm']=float(c.get('throttle',0 if self.ground else .65));f['fcs/flap-cmd-norm']=0
  if self.fighter:f['fcs/tef-manual-override']=0
  if self.fighter:
   f['gear/gear-cmd-norm']=1 if self.ground else 0;f['gear/gear-pos-norm']=1 if self.ground else 0
   f['fcs/speedbrake-cmd-norm']=0
  f.run_ic();f['propulsion/set-running']=-1
  if not self.ground:
   # Trim a steady atmosphere; stochastic disturbance during trim gives a
   # nonreproducible equilibrium. Restore selected turbulence after trimming.
   f['atmosphere/turb-type']=0
   try:f.do_trim(1)
   except Exception:pass
   if self.weather['wind_speed_kts']:
    angle=math.radians(self.weather['wind_from_deg'])
    vn=f['velocities/v-north-fps']-self.weather['wind_speed_kts']*KNOT_FPS*math.cos(angle)
    ve=f['velocities/v-east-fps']-self.weather['wind_speed_kts']*KNOT_FPS*math.sin(angle)
    vd=f['velocities/v-down-fps']
    attitude={p:f[q]*180/math.pi for p,q in [('ic/theta-deg','attitude/theta-rad'),('ic/phi-deg','attitude/phi-rad'),('ic/psi-true-deg','attitude/psi-rad')]}
    f['ic/vn-fps']=vn;f['ic/ve-fps']=ve;f['ic/vd-fps']=vd
    for p,v in attitude.items():f[p]=v
    f.run_ic();f['propulsion/set-running']=-1
  self.weather_controls(c,force=True)
  self.trim=float(f['fcs/pitch-trim-cmd-norm']);self.throttle=float(f['fcs/throttle-cmd-norm']);self.last={}
  self.rig_aileron=float(f['fcs/aileron-cmd-norm']);self.rig_rudder=float(f['fcs/rudder-cmd-norm'])
 def controls(self,c):
  f=self.f
  self.weather_controls(c)
  # API elevator positive = pull aft / pitch up. JSBSim positive elevator deflection pitches down.
  for key,p,sign,lo,hi in [('elevator','fcs/elevator-cmd-norm',-1,-1,1),('aileron','fcs/aileron-cmd-norm',1,-1,1),('rudder','fcs/rudder-cmd-norm',-1,-1,1),('throttle','fcs/throttle-cmd-norm',1,0,1),('trim','fcs/pitch-trim-cmd-norm',1,-1,1),('flaps','fcs/flap-cmd-norm',1,0,1),('brake','fcs/left-brake-cmd-norm',1,0,1),('gear','gear/gear-cmd-norm',1,0,1),('speedbrake','fcs/speedbrake-cmd-norm',1,0,1)]:
   if key in c:
    offset=self.rig_aileron if key=='aileron' else self.rig_rudder if key=='rudder' else 0
    f[p]=min(hi,max(lo,finite(c[key],key)*sign+offset))
  if 'brake' in c:f['fcs/right-brake-cmd-norm']=min(1,max(0,finite(c['brake'],'brake')))
  if self.fighter and 'flaps_manual' in c:f['fcs/tef-manual-override']=int(bool(c['flaps_manual']))
  self.last=c
 def step(self):
  if self.weather['gust_kts']>0 and self.t>=self.next_gust:
   self.f['atmosphere/cosine-gust/start']=1;self.next_gust+=20
  self.f.run();self.t+=DT;self.seq+=1
  self.x+=self.f['velocities/v-east-fps']*FT*DT;self.z-=self.f['velocities/v-north-fps']*FT*DT
 def state(self):
  f=self.f;alpha=f['aero/alpha-deg'];ias=f['velocities/vc-kts']
  d={'unlimited_fuel':self.unlimited_fuel,'seq':self.seq,'time':self.t,'x':self.x,'y':f['position/h-sl-ft']*FT,'z':self.z,'pitch':f['attitude/theta-rad'],'yaw':-f['attitude/psi-rad'],'roll':-f['attitude/phi-rad'],'ias':ias,'tas':f['velocities/vtrue-kts'],'vertical_speed':f['velocities/h-dot-fps']*FT,'rpm':0 if self.fighter else f['propulsion/engine[0]/engine-rpm'],'flap_degrees':0 if self.fighter else f['fcs/flap-pos-deg'],'trim':f['fcs/pitch-trim-cmd-norm'],'throttle':f['fcs/throttle-cmd-norm'],'alpha':alpha,'beta':f['aero/beta-deg'],'groundspeed':f['velocities/vg-fps']*FT,'on_ground':bool(f['gear/wow']),'stall_warning':bool(alpha>12 and ias>15),'fuel_lb':f['propulsion/total-fuel-lbs'],'p':f['velocities/p-rad_sec'],'q':f['velocities/q-rad_sec'],'r':f['velocities/r-rad_sec'],'engine':'JSBSim 1.3.1 C++','model':'JSBSim F-16A Block32 approximation' if self.fighter else 'C170B approximation','error':''}
  if self.fighter:
   d.update({'n1_percent':f['propulsion/engine[0]/n1'],'n2_percent':f['propulsion/engine[0]/n2'],'thrust_lbf':f['propulsion/engine[0]/thrust-lbs'],'mach':f['velocities/mach'],'g_load':f['accelerations/Nz'],'gear_position':f['gear/gear-pos-norm'],'speedbrake_position':f['fcs/speedbrake-pos-deg']/60.,'afterburner':bool(f['fcs/throttle-pos-norm']>1 and f['propulsion/engine[0]/n2']>97)})
   d.update({key:math.degrees(f[prop]) for key,prop in [('left_aileron_deg','fcs/left-aileron-pos-rad'),('right_aileron_deg','fcs/right-aileron-pos-rad'),('elevator_deg','fcs/elevator-pos-rad')]})
   d['rpm']=d['n2_percent']*100 # Compatibility sound input; turbine instruments use N2 explicitly.
   d['lef_degrees']=f['fcs/lef-pos-deg']
   d['flap_degrees']=f['fcs/tef-control']*20
   d['flaps_manual']=bool(f['fcs/tef-manual-override'])
   d['left_aileron_deg']=-f['fcs/left-flaperon-norm']*20
   d['right_aileron_deg']=f['fcs/right-flaperon-norm']*20
   d['stall_warning']=bool(alpha>25 and ias>30)
  if self.regional:
   import geography
   lat=f['position/lat-geod-deg'];lon=f['position/long-gc-deg'];e,n=geography.project(lat,lon);north,east=geography.frame(lat,lon)
   d.update(x=e,z=-n,geodetic_latitude_deg=lat,geodetic_longitude_deg=lon,coordinate_mode=self.coordinate_mode,grid_heading_deg=math.degrees(f['attitude/psi-rad'])+math.degrees(math.atan2(north[0],north[1])))
   vn=f['velocities/v-north-fps']*FT;ve=f['velocities/v-east-fps']*FT
   d.update(velocity_world_north_mps=vn*north[1]+ve*east[1],velocity_world_east_mps=vn*north[0]+ve*east[0])
  if not all(math.isfinite(v) for v in d.values() if isinstance(v,(int,float))):d['error']='nonfinite physics state'
  d.update({'last_reset_id':self.reset_id,'alt_ft':f['position/h-sl-ft'],'fuel_gal':f['propulsion/total-fuel-lbs']/(6.7 if self.fighter else 6),'power_hp':0 if self.fighter else f['propulsion/engine[0]/power-hp']})
  d.update({'weather_settings':dict(self.weather),'terrain_elevation_m':self.terrain_elevation_m,
   'velocity_north_mps':f['velocities/v-north-fps']*FT,
   'velocity_east_mps':f['velocities/v-east-fps']*FT,
   'density_kg_m3':f['atmosphere/rho-slugs_ft3']*515.3788184,
   'total_wind_north_mps':f['atmosphere/total-wind-north-fps']*FT,
   'total_wind_east_mps':f['atmosphere/total-wind-east-fps']*FT,
   'total_wind_down_mps':f['atmosphere/total-wind-down-fps']*FT})
  return d
def serve(port,aircraft='f16'):
 sock=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);sock.bind(('127.0.0.1',port));sock.setblocking(False)
 a=Aircraft(aircraft);peer=None;last=time.monotonic();next_tick=last;paused=True
 while time.monotonic()-last<20:
  try:
   while True:
    data,peer=sock.recvfrom(16384);c=json.loads(data);last=time.monotonic()
    if c.get('action')=='shutdown':return
    if c.get('action')=='reset' and (int(c.get('reset_id',0))!=a.reset_id or 'reset_id' not in c):a.reset(c)
    paused=bool(c.get('paused',paused));a.controls(c)
  except BlockingIOError:pass
  except Exception as e:
   if peer:sock.sendto(json.dumps({'error':str(e)}).encode(),peer)
  now=time.monotonic()
  if now>=next_tick:
   if not paused:a.step()
   if peer:sock.sendto(json.dumps(a.state(),allow_nan=False).encode(),peer)
   next_tick+=DT
   if now-next_tick>.2:next_tick=now
  else:time.sleep(min(.001,next_tick-now))
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=49017);parser.add_argument('--aircraft',choices=('f16','c170b'),default='f16');args=parser.parse_args();serve(args.port,args.aircraft)



