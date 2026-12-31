import json,hashlib
from pathlib import Path
r=Path(__file__).resolve().parents[1];d=r/'Docs/FlightGear-Parity';o=r/'Saved/Validation/Density-20261216';b=r/'WindowsBuild-VR-Candidate'
j=json.loads((o/'release.json').read_text());assert j['passed']
with (b/'Flightline/Binaries/Win64/Flightline.exe').open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==j['build_sha256']
settings=json.loads((o/'preserved-settings.json').read_text(encoding='utf-8-sig'))
j.update(promoted=True,current_build='WindowsBuild-VR-Candidate/Flightline.exe',preserved_settings=settings)
for p in [o/'release.json',b/'DENSITY-RELEASE.json']:p.write_text(json.dumps(j,indent=2)+'\n')
summary=[]
for row in j['comparison']['flights']:
 a=row['baseline'];c=row['adaptive'];w=row['adaptive_work']
 summary.append(f"{row['city']}: peak parts {row['baseline_max_parts']:,} -> {w['city_max_rendered_building_parts']:,}; median {a['median_ms']:.2f} -> {c['median_ms']:.2f}ms; p95 {a['p95_ms']:.2f} -> {c['p95_ms']:.2f}ms; max {c['max_ms']:.2f}ms")
text='''# Automatic scenery density

No extra setup is needed. The simulator measures frame-time headroom and adds mapped distant houses in stages, up to an approximately14km ring where capacity permits. It reduces optional detail under load and can recover after sustained spare capacity returns. Original nearby building detail remains; no invented town grids are added.

Small distant buildings use cheaper instanced shapes. Nearby mapped polygons and courtyards stay intact. Instance uploads remain bounded; resolution, textures, shadows and other saved graphics preferences are unchanged. The actual density varies with the view, location, loading and available hardware capacity. VR uses a conservative separate ceiling and resets its calibration on stereo changes.

Three paired100second moving desktop flights passed the declared5percent median/p95 and10percent p99 tolerances, with no frames over50ms after the first10seconds. This is measured desktop performance, not a universal zero-cost guarantee or a new physical Quest3S certification.

'''+ '\n\n'.join(summary)+'''

Full evidence: DENSITY-RELEASE.json and Saved/Validation/Density-20261216/release.json. Source scenery remains15,394,724mapped building parts; the change displays more of them economically. Generic facades, source omissions, distant simplified shapes and previous geographic limitations remain. Joystick calibration, session and graphics preferences are preserved. Previous build: WindowsBuild-VR-Previous-Density-20261216. Simulator left closed.
'''
for p in [r/'DENSITY.md',b/'DENSITY.md']:p.write_text(text,encoding='utf-8')
for p in [r/'TOWNS.md',b/'TOWNS.md']:
 with p.open('a',encoding='utf-8') as f:f.write('\n\nCurrent runtime adds automatic density within a measured frame-time budget. See DENSITY.md and DENSITY-RELEASE.json for the current executable identity and performance; TOWNS-RELEASE.json is the preceding data-release baseline.\n')
historical=b/'TOWNS-RELEASE.json'
if historical.exists():
 x=json.loads(historical.read_text());x.update(historical_release=True,current_runtime_identity='DENSITY-RELEASE.json');historical.write_text(json.dumps(x,indent=2)+'\n')
s=json.loads((d/'STATUS.json').read_text(encoding='utf-8-sig'));s['phase']='Adaptive mapped scenery density promoted after paired moving-flight acceptance';s['current_runtime']+='; automatic optional distant building density within measured frame budget'
s['density']=dict(promoted=True,report='Saved/Validation/Density-20261216/release.json',build_sha256=j['build_sha256'],rollback=j['rollback'],native_tests=36,physical_current_build_vr_review=False)
s['current_release']=dict(binary_sha256=j['build_sha256'],report=s['density']['report'],native_tests_passed=36,physical_headset_acceptance='NOT_REPEATED_THIS_BUILD',previous_build=j['rollback'])
(d/'STATUS.json').write_text(json.dumps(s,indent=2)+'\n')
req=json.loads((d/'requirements.json').read_text())
for row in req['requirements']:
 if row['id'] in ('WORLD-08','WORLD-12'):
  row['evidence']=list(dict.fromkeys(row['evidence']+['Saved/Validation/Density-20261216/release.json','DENSITY.md']))
  row['status']='PARTIAL'
  row['gap']+=' Adaptive optional mapped detail now passes paired desktop frame-time gates; physical VR cadence and full original acceptance remain open.'
(d/'requirements.json').write_text(json.dumps(req,indent=2)+'\n')
for name in ['START-HERE.md','WORK-2026-12-16-DENSITY.md']:
 with (d/name).open('a',encoding='utf-8') as f:f.write('\n\n## Adaptive scenery density release\n\n'+text.split('# Automatic scenery density\n',1)[1])
print('Density release identity, user guide, requirements and handoff updated.')
