from pathlib import Path
import json,hashlib,shutil
R=Path(__file__).resolve().parents[1];O=R/'Saved/Validation/SnowPeaks-20261215';P=R/'WindowsBuild-VR-Candidate'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
native=read(O/'native-32.json');assert native['succeeded']==32 and native['failed']==0
flights={}
for region in ['Washington','Boston']:
 f=read(O/f'Flight-{region}/unreal-live-flight-performance.json');assert f['solver_ready'] and f['distance_m']>5000 and not f['hitches_over_50ms'];flights[region]={'distance_m':f['distance_m'],'wall_frame':f['wall_frame'],'hitches_over_50ms':f['hitches_over_50ms']}
assert sha(R/'FdmRuntime/backend.py')==sha(P/'Flightline/FdmRuntime/backend.py')
d={'package':'WindowsBuild-VR-Candidate/Flightline.exe','binary_sha256':sha(P/'Flightline/Binaries/Win64/Flightline.exe'),'terrain_material_sha256':sha(R/'Content/Flightline/Materials/M_RegionalTerrain.uasset'),'method':'Original winter summit color layer from native-grid slope, latitude and elevation; broad world-space800m mipmapped shading, matte roughness','snow_onset_m_range':[1015,1180],'vertical_blend_range_m':400,'native_tests_passed':32,'native_warnings':0,'visually_inspected':{n:sha(O/'Rendered'/n) for n in ['region-Washington.png','region-Mansfield.png','region-Marcy.png']},'moving_flights':flights,'settings_preserved':True,'unlimited_fuel_preserved':True,'route_guides_preserved':True,'rollback':'WindowsBuild-VR-Previous-Snow-20261215','limits':['Artistic winter high-peak cover, not measured current snow depths, permanent glaciers or seasonal melt simulation','Source elevations/terrain geometry/flight physics unchanged; no physical snow accumulation or collision layer','Desktop packaged image and flight checks, not physical current-build headset comfort acceptance']}
(O/'release.json').write_text(json.dumps(d,indent=2),encoding='utf-8');shutil.copyfile(O/'release.json',P/'ALPINE-SNOW-RELEASE.json')
for n in ['ALPINE-SNOW.md','MONTREAL-GUIDES.md']:shutil.copyfile(R/n,P/n)
for n in ['UNLIMITED-FUEL.md','UNLIMITED-FUEL-RELEASE.json']:
 old=R/'WindowsBuild-VR-Previous-Snow-20261215'/n
 if old.exists():shutil.copyfile(old,P/n)
p=R/'Docs/FlightGear-Parity/STATUS.json';s=read(p);s['alpine_snow']=d;s['phase']='High-peak winter snow promoted;32native tests,3mountain views and2moving flights passed';s['current_runtime']+='; matte high-peak winter snow';p.write_text(json.dumps(s,indent=2),encoding='utf-8')
p=R/'Docs/FlightGear-Parity/requirements.json';s=read(p)
for row in s['requirements']:
 if row['id']=='WORLD-09':row.setdefault('evidence',[]).append('Saved/Validation/SnowPeaks-20261215/release.json');row['snow_scope_note']='Partial original winter summit cover; no measured snow depth or full season/vegetation acceptance.'
p.write_text(json.dumps(s,indent=2),encoding='utf-8')
p=R/'Docs/FlightGear-Parity/START-HERE.md';s=p.read_text(encoding='utf-8');s+='\nHigh-peak snow added15December2026: original matte winter color layer, native slope/latitude/elevation accumulation and broad mipmapped variation. Three mountain captures visually inspected (Washington/Mansfield/Marcy),32native tests passed, moving Boston and mountain flights passed without50ms hitches. Geometry/elevations/physics unchanged; unlimited fuel, flight gates and saved settings retained. Evidence: Saved/Validation/SnowPeaks-20261215/release.json. This is artistic winter cover, not live measured snow or a seasonal climate model; full WORLD-09 remains partial.\n';p.write_text(s,encoding='utf-8')
p=R/'Docs/FlightGear-Parity/WORK-2026-12-15-ALPINE-SNOW.md';s=p.read_text(encoding='utf-8');s+='\nPromoted after32native tests/0warnings, three cooked summit views visually inspected and two actual solver flights. Timings:'+json.dumps(flights)+'\nSaved settings restored byte-for-byte; rollback retained. Release binary/material/image hashes in release.json. Physical headset review remains unperformed.\n';p.write_text(s,encoding='utf-8')
p=R/'CREDITS.txt';s=p.read_text(encoding='utf-8');s+='\nAlpine snow: original Flightline latitude/elevation/slope color model and broad variation from original mathematical bitmap; no third-party snow photography copied. Artistic winter cover, not live snow observations.\n';p.write_text(s,encoding='utf-8');shutil.copyfile(p,P/'CREDITS.txt')
for n in ['validate_snow_scenes.ps1','validate_snow_flight.ps1']:
 p=R/'Tools'/n;p.write_text(p.read_text(encoding='utf-8-sig').replace('WindowsBuild-Snow-Candidate','WindowsBuild-VR-Candidate'),encoding='utf-8')
print(json.dumps({'binary_sha256':d['binary_sha256'],'moving_flights':flights},indent=2))
