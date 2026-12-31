"""Temporary neutral-input benchmark fixture; never a user calibration result."""
import ctypes,hashlib,json,time
from pathlib import Path
from contextlib import contextmanager

def sample():
 from ctypes import wintypes as w
 class Caps(ctypes.Structure):
  _fields_=[('mid',w.WORD),('pid',w.WORD),('name',w.WCHAR*32)]+[(n,w.UINT) for n in ('xmin','xmax','ymin','ymax','zmin','zmax','buttons','periodmin','periodmax','rmin','rmax','umin','umax','vmin','vmax','caps','maxaxes','numaxes','maxbuttons')]+[('regkey',w.WCHAR*32),('oem',w.WCHAR*260)]
 class Position(ctypes.Structure):
  _fields_=[(n,w.DWORD) for n in ('size','flags','x','y','z','r','u','v','buttons','buttonnumber','pov','reserved1','reserved2')]
 api=ctypes.WinDLL('winmm')
 for slot in range(api.joyGetNumDevs()):
  c=Caps();p=Position();p.size=ctypes.sizeof(p);p.flags=255
  if api.joyGetDevCapsW(slot,ctypes.byref(c),ctypes.sizeof(c)) or (c.mid,c.pid)!=(0x046d,0xc215) or api.joyGetPosEx(slot,ctypes.byref(p)):continue
  assert not p.buttons,'Release joystick buttons before an unattended flight benchmark'
  centers=[]
  for axis in ('x','y','r'):
   lo,hi=getattr(c,axis+'min'),getattr(c,axis+'max');assert hi>lo
   centers.append((getattr(p,axis)-lo)/(hi-lo))
  return centers
 return None

@contextmanager
def neutral_input(package,folder,reader=sample):
 """Center the diagnostic fixture at a stable sampled position, then restore bytes.

 This measures scenery performance, not physical neutral calibration or handling.
 A persistent backup and restoration record survive an interrupted test host.
 """
 folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
 path=Path(package)/'Flightline/Saved/Controls/Logitech046D-C215-center.txt'
 values=reader();record={'scope':'Temporary unattended benchmark input fixture; not user calibration','connected':values is not None,'restored':False}
 if values is None:
  record['restored']=True;(folder/'joystick-fixture.json').write_text(json.dumps(record,indent=2),encoding='utf-8');yield record;return
 # WinMM can return a synthetic0.5 center on its first poll. Let the driver
 # settle before checking stability or creating the temporary fixture.
 time.sleep(.35);values=reader()
 assert values is not None,'Joystick disconnected during fixture preparation'
 assert len(values)==3 and all(.1<v<.9 for v in values),'Unsafe temporary fixture center; no calibration changed'
 time.sleep(.2);again=reader()
 assert again and all(abs(a-b)<.015 for a,b in zip(values,again)),'Joystick moved during fixture preparation; no calibration changed'
 original=path.read_bytes();digest=hashlib.sha256(original).hexdigest()
 backup=folder/'joystick-calibration-original.txt';backup.write_bytes(original)
 record.update(original_sha256=digest,fixture_centers=values,backup=str(backup))
 log=folder/'joystick-fixture.json';log.write_text(json.dumps(record,indent=2),encoding='utf-8')
 try:
  path.write_bytes(('v1 '+' '.join(f'{v:.9f}' for v in values)+'\n').encode('utf-8'))
  yield record
 finally:
  temporary=path.with_suffix('.restore');temporary.write_bytes(original);temporary.replace(path)
  assert hashlib.sha256(path.read_bytes()).hexdigest()==digest,'Calibration restoration failed'
  record['restored']=True
  end=reader();record['exit_centers']=end
  record['stable_at_exit']=end is not None and all(abs(a-b)<.015 for a,b in zip(values,end))
  log.write_text(json.dumps(record,indent=2),encoding='utf-8')
  assert record['stable_at_exit'],'Joystick moved during benchmark; calibration restored, route must be rerun'
