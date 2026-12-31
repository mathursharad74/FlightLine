import ctypes as c,json,time,statistics,sys,hashlib
from datetime import datetime
from pathlib import Path
class J(c.Structure):_fields_=[(n,c.c_uint32) for n in ('size','flags','x','y','z','r','u','v','buttons','buttonnum','pov','reserved1','reserved2')]
class Caps(c.Structure):
 _fields_=[('mid',c.c_ushort),('pid',c.c_ushort),('name',c.c_wchar*32)]+[(n,c.c_uint32) for n in ('xmin','xmax','ymin','ymax','zmin','zmax','buttons','periodmin','periodmax','rmin','rmax','umin','umax','vmin','vmax','caps','maxaxes','numaxes','maxbuttons')]+[('regkey',c.c_wchar*32),('oem',c.c_wchar*260)]
w=c.WinDLL('winmm');selected=None
for slot in range(w.joyGetNumDevs()):
 caps=Caps()
 if w.joyGetDevCapsW(slot,c.byref(caps),c.sizeof(caps))==0 and (caps.mid,caps.pid)==(0x46d,0xc215):selected=(slot,caps);break
if selected is None:raise SystemExit('Supported Logitech joystick not detected; calibration unchanged')
slot,caps=selected;rows=[]
for i in range(300):
 j=J();j.size=c.sizeof(j);j.flags=255
 if w.joyGetPosEx(slot,c.byref(j))!=0:raise SystemExit('Joystick read failed; calibration unchanged')
 rows.append([(v-lo)/(hi-lo) for v,lo,hi in ((j.x,caps.xmin,caps.xmax),(j.y,caps.ymin,caps.ymax),(j.r,caps.rmin,caps.rmax))]);time.sleep(.01)
# Discard driver warmup: WinMM can initially report a synthetic0.5 center.
rows=rows[40:]
centers=[statistics.median(r[k] for r in rows) for k in range(3)];spans=[max(r[k] for r in rows)-min(r[k] for r in rows) for k in range(3)]
report=dict(device=caps.name,vendor=caps.mid,product=caps.pid,samples=len(rows),centers=centers,spans=spans,saved=False)
save='--save' in sys.argv
if save and '--released-stick-confirmed' not in sys.argv:raise SystemExit('Confirm the operator released/centered the stick before saving; calibration unchanged')
stamp=datetime.now().strftime('%Y%m%d')
p=Path('Saved/Validation/'+(('JoystickCalibration-' if save else 'JoystickCalibrationVerification-')+stamp+'.json'));p.parent.mkdir(parents=True,exist_ok=True)
if save and max(spans)<=.02 and all(.1<x<.9 for x in centers):
 target=Path('WindowsBuild-VR-Candidate/Flightline/Saved/Controls/Logitech046D-C215-center.txt');target.parent.mkdir(parents=True,exist_ok=True)
 if target.exists():
  original=target.read_bytes();digest=hashlib.sha256(original).hexdigest();backup=target.with_suffix('.txt.before-'+digest[:12]);backup.write_bytes(original);report.update(previous_sha256=digest,backup=str(backup))
 target.write_text('v1 '+' '.join(f'{x:.9f}' for x in centers)+'\n');report.update(saved=True,path=str(target))
elif save:report['reason']='Unstable axes or grip away from center; no calibration saved'
else:
 target=Path('WindowsBuild-VR-Candidate/Flightline/Saved/Controls/Logitech046D-C215-center.txt')
 saved=list(map(float,target.read_text().split()[1:]))
 def mapped(v,center):
  n=(v-center)/(1-center if v>=center else center)
  return 0 if abs(n)<=.07 else (1 if n>0 else -1)*(abs(n)-.07)/.93
 maximum=[max(abs(mapped(r[k],saved[k])) for r in rows) for k in range(3)]
 report.update(mapped_max_abs=maximum,neutral_verified=all(x==0 for x in maximum))
p.write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
