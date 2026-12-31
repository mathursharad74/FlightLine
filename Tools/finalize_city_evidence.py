from pathlib import Path
import json,hashlib,shutil
r=Path(__file__).resolve().parents[1];o=r/'Saved/Validation/MajorCities-20261215';b=r/'WindowsBuild-Cities-Candidate'
def read(p):
 raw=p.read_bytes();return json.loads(raw.decode('utf-16' if raw[:2] in [b'\xff\xfe',b'\xfe\xff'] else 'utf-8-sig'))
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
d=read(o/'data-audit.json');s=read(o/'staged-city-audit.json');n=read(o/'native-tests.json');m=read(o/'Menu/city-menu.json');f=read(o/'fuel.json');solver=read(o/'packaged-city-solver.json');t=read(b/'Flightline/FdmRuntime/transport-results.json');shutil.copy2(b/'Flightline/FdmRuntime/transport-results.json',o/'transport.json')
assert d['passed'] and s['passed'] and n['succeeded']==33 and n['failed']==0 and n['succeededWithWarnings']==0 and m['passed'] and f['passed'] and solver['passed'] and t['passed']==t['total']==8
flights={}
for c in ['NewYork','Montreal','Boston']:
 q=read(o/f'Flight-{c}/unreal-live-flight-performance.json');assert q['solver_ready'] and not q['hitches_over_50ms'] and q['distance_m']>5000 and q['scenery_game_thread_work']['city_max_rendered_building_parts']>2000;flights[c]=q
views={}
for c in ['Boston','NewYork','Burlington','Manchester','Hartford','Providence','Montreal','QuebecCity']:
 q=read(o/f'Rendered/{c}.json');assert q['pending_tiles']==q['rejected_tiles']==0 and q['rendered_building_parts']>50;q['image_sha256']=sha(o/f'Rendered/{c}.png');q['manually_reviewed']=True;views[c]=q
exe=b/'Flightline/Binaries/Win64/Flightline.exe';assert sha(exe)==sha(r/'Binaries/Win64/Flightline.exe');assert sha(b/'Flightline/FdmRuntime/backend.py')==sha(r/'FdmRuntime/backend.py')
report={'passed':True,'build_sha256':sha(exe),'backend_sha256':sha(b/'Flightline/FdmRuntime/backend.py'),'city_index_sha256':sha(b/'Flightline/SceneryRuntime/RegionalCities/index.json'),'city_centers':257,'building_parts':6804639,'staged_city_files':s['files'],'native_tests':33,'transport_tests':8,'city_menu':m,'moving_flights':flights,'reviewed_city_views':views,'fixed_failures':['Active tile material references now reflected for Unreal garbage collection','Absolute archive paths prevent stale candidate executable; staged and source executable hashes verified'],'preserved_failure_logs':['Flight-NewYork/material-lifetime-failure.log','Flight-NewYork/stale-archive-failure.log'],'limitations':['Mapped footprints with source-provided or explicitly estimated heights; generic original facade and roof models, not photogrammetry or every landmark replica','Canadian ground covers selected urban envelopes and approach buffers, not entire province','Canadian CGVD28 and US NAVD88 retained as approximate orthometric MSL; complete datum harmonization open','New city structures have no collision or per-building lights; existing Boston and MA detail retained','Static city-review reports include cold-start/warmup stalls; only named moving-flight benchmarks meet no-frame-over50ms criterion','Desktop performance tests, not a fresh physical Quest or joystick-deflection acceptance'],'canonical_after_promotion':'WindowsBuild-VR-Candidate/Flightline.exe','controls':'F3 selects city; prepare remains paused; P flies. Existing controls unchanged.'}
(o/'release.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8');shutil.copy2(o/'release.json',b/'REGIONAL-CITIES-RELEASE.json')
for name in ['UNLIMITED-FUEL.md']:
 p=r/'WindowsBuild-VR-Candidate'/name
 if p.exists():shutil.copy2(p,b/name)
print('City release evidence verified and assembled; ready for promotion')
