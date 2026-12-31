"""Require measured performance, real visual review and current binary identity."""
import json,hashlib,runpy
from pathlib import Path
r=Path(__file__).resolve().parents[1];out=r/'Saved/Validation/Density-20261216';build=r/'WindowsBuild-Density-Candidate'
def read(p):
 b=p.read_bytes();return json.loads(b.decode('utf-16' if b[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'))
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
runpy.run_path(str(r/'Tools/compare_density_flights.py'))
native=read(out/'native-tests.json');assert native['succeeded']==36 and native['failed']==native['succeededWithWarnings']==0
audit=read(out/'package-audit.json');assert audit['passed'] and audit['scenery_files']==121565
visual=read(out/'visual-review.json');assert visual['inspected'] is True and len(visual['images'])==3
for row in visual['images']:
 assert sha(out/'Views'/row['file'])==row['sha256']
 j=read(out/'Views'/row['file'].replace('.png','.json'));assert j['pending_tiles']==j['rejected_tiles']==0
exe=build/'Flightline/Binaries/Win64/Flightline.exe';binary=sha(exe);assert binary==sha(r/'Binaries/Win64/Flightline.exe')
sources=['FlightlineCityScenery.cpp','FlightlineCityScenery.h','FlightlineDensityBudget.h','FlightlineDensityAutomation.cpp','FlightlineValidationDriver.cpp','FlightlineValidationDriver.h']
for name in sources:assert (r/'Source/Flightline'/name).stat().st_mtime<=exe.stat().st_mtime,name
report=dict(passed=True,build_sha256=binary,previous_build_sha256=read(r/'Saved/Validation/AllTowns-20261215/release.json')['build_sha256'],
 data_audit=audit,comparison=read(out/'flight-comparison.json'),native_tests=36,visual_review=visual,
 source_sha256={name:sha(r/'Source/Flightline'/name) for name in sources},
 implementation='Original near5km detail retained; optional mapped small-building instances extend in four steps up to14km. Calibrated p95 budget with immediate retreat, cooldown, substantial-headroom recovery and conservative stereo ceiling. Instance batches bounded at2048; no resolution/shadow/texture changes.',
 package_scope='Fresh monolithic game binary plus unchanged accepted cooked art/solver/scenery. All121565copied town files verified before final binary-only recovery update; initial audited binary identity retained in data_audit.',
 validation_scope='Three paired100s moving desktop flights, first10s excluded, RTX5060 Laptop GPU at1920x1080. Individual results and declared tolerances retained, not a universal no-cost or physical VR certification.',
 limitations=['Desktop median/p95 tolerance5percent and p99 tolerance10percent account for measurement variation; density can retreat to original level under load.',
  'Maximum ring is a bound, not guaranteed active everywhere. Additional distant small polygons use simplified bounding boxes; courtyard holes never filled by optional proxies.',
  'Source map completeness, generic facades, prior terrain/datum/shoreline limitations remain.',
  'Current physical Quest3S and joystick tests not repeated. Stereo protection is native logic tested, not headset cadence certification.'],
 rollback='WindowsBuild-VR-Previous-Density-20261216')
for p in [out/'release.json',build/'DENSITY-RELEASE.json']:p.write_text(json.dumps(report,indent=2)+'\n')
print('Density release accepted:',binary)
