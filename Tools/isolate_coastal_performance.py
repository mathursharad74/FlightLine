from pathlib import Path
import json,shutil,subprocess,os,time,sys
R=Path.cwd();B=R/'Saved/StagedBuilds/Windows';C=R/'WindowsBuild-VR-Candidate';O=R/'Saved/Validation/CoastalSurfaces-20261218';K=O/'PerfIsolation';K.mkdir(exist_ok=True);P=K/'CandidatePaks';P.mkdir()
for p in (B/'Flightline/Content/Paks').iterdir():
 if p.is_file():shutil.copy2(p,P/p.name);shutil.copy2(C/'Flightline/Content/Paks'/p.name,p)
exe=B/'Flightline/Binaries/Win64/Flightline.exe';shutil.copy2(exe,K/'candidate.exe');shutil.copy2(C/'Flightline/Binaries/Win64/Flightline.exe',exe)
protected={r:(C/'Flightline/Saved'/r).read_bytes() for r in ['Controls/Logitech046D-C215-center.txt','Flightline/session-v1.json','Config/Windows/GameUserSettings.ini']}
for r,b in protected.items():(B/'Flightline/Saved'/r).write_bytes(b)
sys.path.insert(0,str(R/'Tools/Scenery'));from joystick_fixture import neutral_input
env=os.environ.copy()
for k in ('PYTHONHOME','PYTHONPATH'):env.pop(k,None)
D=K/'AcceptedBaseline';D.mkdir()
try:
 with neutral_input(B,D):
  with (D/'process.log').open('w') as log:subprocess.run([str(exe),'-notraceserver','-nohmd','-FlightlineDesktop','-FlightlineFreeFlight','-unattended','-Windowed','-ResX=1280','-ResY=720','-ForceRes','-FlightlineStartCity=4930956','-FlightlineCityBenchmark','-FlightlineLiveFlightBenchmark','-FlightlineLiveFlightSeconds=45','-FlightlinePacedBenchmark','-FlightlineAutomationPilot',f'-abslog={D}/game.log'],cwd=os.environ['TEMP'],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=150,check=True)
 p=B/'Flightline/Saved/Validation/unreal-live-flight-performance.json';b=p.read_bytes();j=json.loads(b.decode('utf-16' if b[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'));(D/'report.json').write_text(json.dumps(j,indent=2),encoding='utf-8');print({k:j.get(k) for k in ['solver_ready','distance_m','wall_frame','gpu']},flush=True)
finally:
 shutil.copy2(K/'candidate.exe',exe)
 for p in P.iterdir():shutil.copy2(p,B/'Flightline/Content/Paks'/p.name)
 for r,b in protected.items():(B/'Flightline/Saved'/r).write_bytes(b)
