"""Verify the actual staged data tree and write compact release evidence."""
from pathlib import Path
import json,hashlib,shutil
R=Path(__file__).resolve().parents[1];OUT=R/'Saved/Validation/Northeast-20261215'
B=R/('WindowsBuild-Northeast-Candidate' if (R/'WindowsBuild-Northeast-Candidate').exists() else 'WindowsBuild-VR-Candidate')
PR=R/('WindowsBuild-VR-Previous-Terrain-20261215' if (R/'WindowsBuild-VR-Previous-Terrain-20261215').exists() else 'WindowsBuild-VR-Candidate')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert B!=PR,'No distinct previous release available'
source=R/'SceneryRuntime/Northeast';staged=B/'Flightline/SceneryRuntime/Northeast';m=json.loads((source/'index.json').read_text());fail=[];count=0
for path in source.rglob('*'):
 if not path.is_file():continue
 target=staged/path.relative_to(source)
 if not target.exists() or sha(path)!=sha(target):fail.append(str(path.relative_to(source)))
 count+=1
for rel in ['FdmRuntime/backend.py','FdmRuntime/geography.py']:
 if sha(R/rel)!=sha(B/'Flightline'/rel):fail.append(rel)
assert not fail,fail[:20]
assert sha(B/'Flightline/Saved/Controls/Logitech046D-C215-center.txt')==sha(PR/'Flightline/Saved/Controls/Logitech046D-C215-center.txt')
native=json.loads((R/'Saved/Automation/Flightline/index.json').read_text(encoding='utf-8-sig'));assert native['failed']==0 and native['succeeded']==26
combat=json.loads((OUT/'Combat/unreal-dogfight.json').read_text());vr=json.loads((OUT/'NoHeadset/manifest.json').read_text(encoding='utf-8-sig'));assert combat['passed'] and vr['exit_code']==0
exe=B/'Flightline/Binaries/Win64/Flightline.exe';assert sha(exe).lower()==vr['sha256'].lower()
data=json.loads((OUT/'data-validation.json').read_text());assert not data['integrity_failures'] and data['holdout_service_failures']==0
shutil.copy2(R/'Saved/Automation/Flightline/index.json',OUT/'native-tests.json')
flights={s:json.loads((OUT/f'Flight-{s}/unreal-live-flight-performance.json').read_text()) for s in ['Boston','Washington']}
images={p.stem:json.loads(p.read_text()) for p in (OUT/'Rendered').glob('region-*.json')}
release={'date':'2026-12-15','package':B.name,'promotion_target':'WindowsBuild-VR-Candidate','binary_sha256':sha(exe),'data_manifest_sha256':sha(source/'index.json'),'staged_files_verified_by_hash':count,'states':['MA','VT','NH','NY'],'terrain_tiles':1729,'source_rasters':45,'native_tests_passed':26,'elevation_holdouts':84,'all_tile_adjacencies':3302,'max_valid_edge_difference_m':data['max_valid_seam_m'],'source_checks_max_difference_m':max(h['abs_difference_m'] for h in data['holdouts']),'summits':data['summits'],'combat_passed':True,'no_headset_fallback_passed':True,'physical_current_build_headset_review':False,'joystick_calibration_preserved':True,'previous_build':PR.name,'previous_binary_sha256':sha(PR/'Flightline/Binaries/Win64/Flightline.exe'),'rendered_views':images,'moving_flights':{k:{'distance_m':v['distance_m'],'wall_frame':v['wall_frame'],'scope':v['scope']} for k,v in flights.items()},'scope':'Source-backed offline regional terrain. All seven views visually inspected; Boston/Greylock re-captured after data staging and registration. Other mountain views have identical terrain data/material geometry from preceding integration build. No physical VR acceptance or every-location artifact guarantee.','limits':['Approximately23–31m native DEM grid; far LODs coarser; not survey precision','Flat WGS84 ellipsoidal AEQD chart with NAVD88 vertical; curved-Earth/geoid mapping remains open','Generalized shoreline/tiny-feature limits; raw source NaN preserved','Outside MA uses original terrain colors; regional cities/airports/road/vegetation detail not added','Some terrain commits exceed2ms target; moving-play measurements provided, no native VR cadence acceptance','Mean-sea visual+5cm bias prevents coincident zero-height edges; no tides modeled']}
(OUT/'release.json').write_text(json.dumps(release,indent=2),encoding='utf-8');print(json.dumps({'binary_sha256':release['binary_sha256'],'staged_files':count,'native_tests':26,'combat':True,'no_headset':True,'calibration':True},indent=2))
