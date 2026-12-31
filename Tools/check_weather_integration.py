"""Independent portable-process / loopback UDP weather integration acceptance.

Launches only its own backend on 127.0.0.1:49027, never connects to the game.
Tests real JSON settings, pause/reset/finite behavior and atmosphere vectors.
"""
import json,math,socket,subprocess,time,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];FDM=ROOT/'FdmRuntime';PORT=49027
CHECKS=[]
def record(name,passed,value,expected):
 CHECKS.append({'name':name,'passed':bool(passed),'measured':value,'expected':expected})
def finite_tree(value):
 if isinstance(value,(float,int)):return math.isfinite(value)
 if isinstance(value,dict):return all(finite_tree(v) for v in value.values())
 if isinstance(value,list):return all(finite_tree(v) for v in value)
 return True
def main():
 probe=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
 try:probe.bind(('127.0.0.1',PORT))
 finally:probe.close()
 sock=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);sock.bind(('127.0.0.1',0));sock.settimeout(.2)
 child=subprocess.Popen([str(FDM/'python/python.exe'),str(FDM/'backend.py'),'--port',str(PORT)],
  cwd='C:/Windows/Temp',stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=0x08000000)
 def send(message):sock.sendto(json.dumps(message).encode(),('127.0.0.1',PORT))
 def exchange(message,predicate,timeout=3):
  sock.setblocking(False)
  try:
   while True:sock.recv(16384)
  except (BlockingIOError,ConnectionResetError):pass
  finally:sock.settimeout(.2)
  send(message);until=time.monotonic()+timeout
  while time.monotonic()<until:
   try:
    data=json.loads(sock.recv(16384))
    if predicate(data):return data
   except (socket.timeout,ConnectionResetError):send(message)
  raise TimeoutError(f'No matching actual backend state: {message}')
 try:
  state=exchange({'paused':True},lambda s:'weather_settings' in s)
  record('Portable backend starts outside project cwd',state.get('engine')=='JSBSim 1.3.1 C++',state.get('engine'),'actual compiled solver')
  defaults={'wind_speed_kts':0,'wind_from_deg':0,'gust_kts':0,'turbulence_norm':0,'temp_c':15,'qnh_hpa':1013.25}
  record('Default calm standard atmosphere',state['weather_settings']==defaults,state['weather_settings'],defaults)
  selected={'wind_speed_kts':18,'wind_from_deg':270,'gust_kts':6,'turbulence_norm':.2,'temp_c':30,'qnh_hpa':990}
  state=exchange(dict(selected,paused=True),lambda s:s.get('weather_settings')==selected)
  for name,value in selected.items():record('Paused JSON edit reaches solver: '+name,state['weather_settings'][name]==value,state['weather_settings'][name],value)
  frozen=state['time'];state=exchange({'paused':True},lambda s:s.get('weather_settings')==selected)
  record('Weather edits do not advance paused flight',state['time']==frozen,state['time'],'same simulationtime')
  state=exchange({'action':'reset','reset_id':901,'mode':'airborne','y':800,'ias':95,'heading':0,'paused':True},lambda s:s.get('last_reset_id')==901)
  record('Weather persists through reset without repeated fields',state['weather_settings']==selected,state['weather_settings'],selected)
  record('Reset remains paused',state['time']==0,state['time'],'zero simulation time')
  state=exchange({'action':'reset','reset_id':901,'mode':'airborne','y':1000,'paused':True},lambda s:s.get('last_reset_id')==901)
  record('Duplicate reset remains idempotent',abs(state['y']-800)<.01,state['y'],'800m originalreset')
  state=exchange({'wind_speed_kts':18,'wind_from_deg':270,'gust_kts':0,'turbulence_norm':0,'paused':False},lambda s:s.get('seq',0)>=24 and s.get('weather_settings',{}).get('turbulence_norm')==0)
  record('West FROM wind produces eastbound airflow',abs(state['total_wind_east_mps']-18*.5144444444)<.01,state['total_wind_east_mps'],'+9.26m/s east')
  record('West FROM wind has no steady north component',abs(state['total_wind_north_mps'])<.01,state['total_wind_north_mps'],'0m/s north')
  record('Airframe moves east under actual crosswind',state['x']>0,state['x'],'east position positive')
  record('Weather flight state is finite',finite_tree(state),state.get('error'),'all scalartelemetry finite')
  state=exchange({'paused':True},lambda s:'seq' in s);frozen=state['time'];time.sleep(.15)
  state=exchange({'temp_c':-10,'qnh_hpa':1030,'paused':True},lambda s:s.get('weather_settings',{}).get('temp_c')==-10)
  record('In-flight pause freezes while changing atmosphere',state['time']==frozen,[frozen,state['time']],'same simulationtime')
  density=state['density_kg_m3']
  state=exchange({'paused':False},lambda s:s.get('time',0)>frozen+.1)
  record('Cold higher-pressure air increases measured density',state['density_kg_m3']>density,[density,state['density_kg_m3']],'actual atmosphere density rises afterintegration')
  state=exchange({'paused':True},lambda s:'weather_settings' in s)
  bounds={'wind_speed_kts':(1000,50),'wind_from_deg':(1000,0),'gust_kts':(1000,30),'turbulence_norm':(1000,1),'temp_c':(1000,45),'qnh_hpa':(-1000,850)}
  for name,(inputvalue,expected) in bounds.items():
   state=exchange({name:inputvalue,'paused':True},lambda s:s.get('weather_settings',{}).get(name)==expected)
   record('Network setting safely bounded: '+name,state['weather_settings'][name]==expected,state['weather_settings'][name],expected)
  saved=dict(state['weather_settings'])
  for name in selected:
   reply=exchange({name:float('nan'),'paused':True},lambda s:'must be finite' in s.get('error',''))
   record('Network nonfinite value rejected: '+name,'must be finite' in reply['error'],reply['error'],'explicit error, no poisonedsimulation')
  state=exchange({'paused':True},lambda s:'weather_settings' in s)
  record('Rejected values preserve prior finite configuration',state['weather_settings']==saved,state['weather_settings'],saved)
  # Visual-only JSON fields must not covertly claim flight effects.
  state=exchange({'rain_norm':1,'snow_norm':1,'cloud_norm':1,'visibility_km':.2,'paused':True},lambda s:'weather_settings' in s)
  record('Visual precipitation does not invent solver icing',state['weather_settings']==saved,state['weather_settings'],'six actual atmosphericsettingsunchanged')
  state=exchange({'action':'reset','reset_id':902,'mode':'runway','terrain_elevation_m':250,'y':252.05,
   'wind_speed_kts':0,'gust_kts':0,'turbulence_norm':0,'temp_c':15,'qnh_hpa':1013.25,'paused':True},lambda s:s.get('last_reset_id')==902)
  record('Terrain elevation survives real reset transport',state['terrain_elevation_m']==250,state['terrain_elevation_m'],'250m measuredground hook')
  state=exchange({'terrain_elevation_m':251,'paused':True},lambda s:s.get('terrain_elevation_m')==251)
  record('Runtime terrain update reaches ground model',state['terrain_elevation_m']==251,state['terrain_elevation_m'],'251m')
  send({'action':'shutdown'});child.wait(timeout=3)
  record('Owned backend shutdown completes',child.returncode==0,child.returncode,'zero exit')
 finally:
  if child.poll() is None:child.terminate();child.wait(timeout=3)
  sock.close()
 report={'scope':'Actual portable backend process and loopback UDP JSON integration. Source UI audit documented separately; no native GUI claim.',
  'port':PORT,'passed':sum(c['passed'] for c in CHECKS),'total':len(CHECKS),'checks':CHECKS}
 path=ROOT/'Saved/Validation/weather-integration.json';path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(report,indent=2))
 print(json.dumps(report,indent=2));return 0 if all(c['passed'] for c in CHECKS) else 1
if __name__=='__main__':sys.exit(main())
