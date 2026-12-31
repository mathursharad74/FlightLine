from pathlib import Path
import sys,os,json,subprocess
R=Path(__file__).resolve().parents[1];B=R/'Saved/StagedBuilds/Windows';O=R/'Saved/Validation/CoastalSurfaces-20261218/PerfIsolation'/('BeachOnly45' if '--enabled' in sys.argv else 'CoastDisabled');O.mkdir(exist_ok=True);env=os.environ.copy();sys.path.insert(0,str(R/'Tools/Scenery'));from joystick_fixture import neutral_input
for k in ('PYTHONHOME','PYTHONPATH'):env.pop(k,None)
with neutral_input(B,O):
 with (O/'process.log').open('w') as log:subprocess.run([str(B/'Flightline/Binaries/Win64/Flightline.exe'),'-notraceserver','-nohmd','-FlightlineDesktop','-FlightlineFreeFlight','-unattended','-Windowed','-ResX=1280','-ResY=720','-ForceRes','-FlightlineStartCity=4930956','-FlightlineCityBenchmark','-FlightlineLiveFlightBenchmark','-FlightlineLiveFlightSeconds=45','-FlightlinePacedBenchmark','-FlightlineAutomationPilot',*([] if '--enabled' in sys.argv else ['-FlightlineLegacyCoastalSurfaces']),f'-abslog={O}/game.log'],cwd=os.environ['TEMP'],env=env,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=150)
p=B/'Flightline/Saved/Validation/unreal-live-flight-performance.json';b=p.read_bytes();j=json.loads(b.decode('utf-16' if b[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'));(O/'report.json').write_text(json.dumps(j,indent=2),encoding='utf-8');print({k:j.get(k) for k in ['distance_m','wall_frame','gpu']})
