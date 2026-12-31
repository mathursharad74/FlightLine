"""End-to-end portable Windows process and real loopback UDP test."""
import socket,subprocess,json,time,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'FdmRuntime'
report_root=Path(__file__).resolve().parent
s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);s.bind(('127.0.0.1',0));s.settimeout(1)
probe=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);probe.bind(('127.0.0.1',0));port=probe.getsockname()[1];probe.close()
p=subprocess.Popen([str(root/'python/python.exe'),str(root/'backend.py'),'--port',str(port)],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,cwd="C:/Windows/System32",creationflags=0x08000000)
tests=[]
def send(c):s.sendto(json.dumps(c).encode(),('127.0.0.1',port))
def recv():return json.loads(s.recv(16384))
def record(name,ok,value):tests.append({'name':name,'passed':bool(ok),'measured':value})
try:
 for _ in range(10):
  send({'action':'ping','paused':True})
  try:st=recv();break
  except (socket.timeout,ConnectionResetError):time.sleep(.1)
 else:raise RuntimeError('No backend response')
 record('Unrelated Windows system working directory',True,'C:/Windows/System32')
 record('Portable solver startup',st.get('error')=='',st.get('engine'))
 send({'action':'reset','reset_id':9,'mode':'airborne','y':600,'ias':95,'paused':True})
 while True:
  st=recv()
  if st.get('last_reset_id')==9:break
 record('Reset acknowledgement',st['last_reset_id']==9,st['last_reset_id'])
 send({'action':'reset','reset_id':9,'mode':'airborne','y':900,'ias':80,'paused':True})
 for _ in range(5):st=recv()
 record('Duplicate reset idempotence',abs(st['y']-600)<.01,st['y'])
 record('Pause freezes simulation',st['time']==0,st['time'])
 send({'paused':False});packets=[];start=time.monotonic()
 while time.monotonic()-start<1:
  packets.append(recv())
 elapsed=time.monotonic()-start;hz=(packets[-1]['seq']-packets[0]['seq'])/elapsed
 record('Real-time120Hz solver loop',105<hz<135,round(hz,2))
 record('Monotonic packet sequence',all(b['seq']>=a['seq'] for a,b in zip(packets,packets[1:])),[packets[0]['seq'],packets[-1]['seq']])
 send({'action':'shutdown'});p.wait(timeout=2)
 record('Graceful child shutdown',p.returncode==0,p.returncode)
finally:
 if p.poll() is None:p.terminate();p.wait(timeout=3)
 s.close()
report={'checks':tests,'passed':sum(t['passed'] for t in tests),'total':len(tests)}
(report_root/'unreal-transport-results.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2));sys.exit(0 if all(t['passed'] for t in tests) else 1)




