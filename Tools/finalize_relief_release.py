from pathlib import Path
import json,hashlib,shutil
R=Path(__file__).resolve().parents[1];O=R/'Saved/Validation/ReliefCoastAsphalt-20261215';P=R/'WindowsBuild-VR-Candidate'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
flights={}
for region in ['Boston','Washington']:
 d=read(O/f'Flight-{region}/unreal-live-flight-performance.json');assert d['solver_ready'] and d['distance_m']>5000 and not d['hitches_over_50ms'];flights[region]={'distance_m':d['distance_m'],'wall_frame':d['wall_frame'],'hitches_over_50ms':d['hitches_over_50ms']}
native=read(O/'native-30.json');assert native['succeeded']==30 and native['failed']==0
assert read(O/'data-audit.json')['passed']
views=['bridge-review-0.png','bridge-review-1.png','bridge-review-2.png','bridge-review-3.png','region-Washington.png','region-Mansfield.png']
release={'date':'2026-12-15','package':'WindowsBuild-VR-Candidate/Flightline.exe','binary_sha256':sha(P/'Flightline/Binaries/Win64/Flightline.exe'),'previous_package':'WindowsBuild-VR-Previous-ReliefCoast-20261215','native_tests':30,'native_failed':0,'data_audit':read(O/'data-audit.json'),'visually_inspected':{n:sha(O/'Rendered'/n) for n in views},'moving_flights':flights,'saved_controls_session_graphics_preserved':True,'physical_headset_review':False,'failed_iteration':'flight-before-upload-guard.json','limits':['NAVD88 source heights are unchanged; native grid approximately23-31m, source uncertainty retained','Quadrant summit loss bounds are sampled LOD criteria, not maximum error over every terrain point','Fine MA municipal/selected coastal hydrography; Census shoreline outside MA remains generalized; artificial docks/corners retained','18cm low-coast visual apron; raw flight physics DEM unchanged; no new collision','Matte asphalt textures add detail; desktop Boston median frame time is slower than previous bridge-only build; no VR performance/comfort claim','Existing detailed roads/airports primarily MA; full six-state scenery and FlightGear parity remain incomplete']}
(O/'release.json').write_text(json.dumps(release,indent=2),encoding='utf-8')
p=R/'Docs/FlightGear-Parity/STATUS.json';d=read(p);d['updated']='2026-12-15';d['phase']='Source-backed mountain relief retained at distance, textured asphalt, fine MA coastal masks promoted;30native tests,6view inspection and2actual flights';d['current_runtime']='WindowsBuild-VR-Candidate/Flightline.exe: relief-aware four-state terrain, fine MA coasts, textured black highways/runways, preserved controls/VR';d['relief_coast_asphalt']=release;p.write_text(json.dumps(d,indent=2),encoding='utf-8')
p=R/'Docs/FlightGear-Parity/requirements.json';d=read(p)
for row in d['requirements']:
 if row['id'] in ['WORLD-03','WORLD-04','WORLD-05','WORLD-07']:
  row.setdefault('evidence',[]).append('Saved/Validation/ReliefCoastAsphalt-20261215/release.json');row['relief_coast_scope_note']='Partial summit/LOD, unchanged-datum and coastal visual evidence; whole-domain acceptance remains open. No status upgrade.'
p.write_text(json.dumps(d,indent=2),encoding='utf-8')
p=R/'Docs/FlightGear-Parity/START-HERE.md';s=p.read_text(encoding='utf-8');s+='\n## Relief, coast and asphalt update —15December2026\n\nCurrent WindowsBuild-VR-Candidate retains measured mountain relief at distance without height exaggeration, fine MA vector coastal boundaries and original matte asphalt/tire-wear textures.30native tests passed;6packaged views inspected; Boston and Washington actual60second flights passed without frames over50ms. Full evidence and per-flight timings: Saved/Validation/ReliefCoastAsphalt-20261215/release.json. Regional source hashes unchanged. Joystick/session/graphics settings preserved; previous build retained. Physical current-build Quest review remains unperformed; detailed coasts outside MA remain generalized. No full FlightGear or six-state scenery claim.\n';p.write_text(s,encoding='utf-8')
p=R/'Docs/FlightGear-Parity/WORK-2026-12-15-RELIEF-COAST-ASPHALT.md';s=p.read_text(encoding='utf-8');s+='\nPromoted with30native tests/0warnings,6actual visual inspections and2actual solver flights. Final frame statistics:'+json.dumps(flights)+'\nRelease identity/data/image hashes and limits in release.json. Saved preferences verified; rollback retained. Physical current-build VR review remains pending.\n';p.write_text(s,encoding='utf-8')
for name in ['validate_surface_views.ps1','validate_relief_scenes.ps1','validate_relief_flight.ps1']:
 p=R/'Tools'/name;p.write_text(p.read_text().replace('WindowsBuild-ReliefCoast-Candidate','WindowsBuild-VR-Candidate'),encoding='utf-8')
for name in ['CREDITS.txt','NORTHEAST-TERRAIN.md']:shutil.copyfile(R/name,P/name)
shutil.copyfile(O/'release.json',P/'RELIEF-COAST-RELEASE.json')
print(json.dumps({'binary_sha256':release['binary_sha256'],'flights':flights},indent=2))
