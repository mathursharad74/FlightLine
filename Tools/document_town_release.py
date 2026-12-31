"""Update the handoff only after the accepted package is promoted."""
import json, hashlib
from pathlib import Path
R = Path(__file__).resolve().parents[1]
D = R/'Docs/FlightGear-Parity'
evidence = 'Saved/Validation/AllTowns-20261215/release.json'
release = json.loads((R/evidence).read_text(encoding='utf-8-sig'))
assert release['passed']
with (R/'WindowsBuild-VR-Candidate/Flightline/Binaries/Win64/Flightline.exe').open('rb') as f:
    assert hashlib.file_digest(f,'sha256').hexdigest() == release['build_sha256']
status = json.loads((D/'STATUS.json').read_text(encoding='utf-8-sig'))
status['phase'] = 'All-town mapped building expansion promoted; further visual fidelity and physical VR acceptance open'
status['active_work_unit'] = 'WORK-2026-12-15-ALL-TOWNS.md'
status['current_runtime'] = 'WindowsBuild-VR-Candidate/Flightline.exe: F3 searchable town/city travel across MA, NY, VT, CT, RI, NH and Quebec; 16,095 settlement catalogue entries and 15,394,724 mapped building parts; prior controls, VR, unlimited fuel, snow and Montreal gates retained'
status['all_towns'] = dict(status.get('all_towns', {}), status='PROMOTED', building_parts=15394724,
    native_tiles=85125, settlement_entries=16095, binary_sha256=release['build_sha256'],
    evidence=evidence, rollback=release['rollback'], physical_current_build_vr_review=False,
    promoted=True, candidate='WindowsBuild-VR-Candidate')
status['current_release'] = dict(binary_sha256=release['build_sha256'], report=evidence,
    native_tests_passed=34, physical_headset_acceptance='NOT_REPEATED_THIS_BUILD', previous_build=release['rollback'])
(D/'STATUS.json').write_text(json.dumps(status,indent=2,ensure_ascii=True)+'\n',encoding='utf-8')
requirements = json.loads((D/'requirements.json').read_text(encoding='utf-8-sig'))
gaps = {
 'WORLD-06':'Existing MA aerial imagery retained. 8,323 original mapped ground atlases support towns, not regional photographic imagery. Coarse new road/coast textures remain visible.',
 'WORLD-08':'15,394,724 mapped building parts across six-state/QC polygons; 16,095 catalogue entries include hamlets/neighborhoods. Ten packaged town views reviewed. Generic facades and source/class-estimated heights, two unsupported offshore structures excluded; not every property or landmark independently verified.',
 'WORLD-12':'85,125 native building tiles; all 121,565 staged files verified. Spatial buckets/bounded scene work passed four actual moving desktop flights without >50ms frames. Selective pack UI and full cache/update contracts remain partial.'}
for row in requirements['requirements']:
    if row['id'] in gaps:
        row['status']='PARTIAL'
        row['evidence']=list(dict.fromkeys(row.get('evidence',[])+[evidence,'TOWNS.md']))
        row['gap']=gaps[row['id']]
(D/'requirements.json').write_text(json.dumps(requirements,indent=2,ensure_ascii=True)+'\n',encoding='utf-8')
timings=[]
for name,flight in release['moving_flights'].items():
    w=flight['wall_frame']
    timings.append(f"{name}: {flight['distance_m']/1000:.2f}km, median {w['median_ms']:.2f}ms / p95 {w['p95_ms']:.2f}ms / max {w['max_ms']:.2f}ms")
entry='''

## Town and rural building expansion

Promoted WindowsBuild-VR-Candidate with 15,394,724 mapped building parts in 85,125 native tiles across MA, NY, VT, CT, RI, NH and Quebec. F3 searches 16,095 settlement entries (including neighborhoods/hamlets); search e.g. MA Lexington, select Prepare town/city flight, then P. Exact-name priority, duplicate-place coordinates, no-match clearing and safe paused solver reset are verified. Six documented inhabited-center travel overrides retain raw catalogue locations. Northern geodesy domain extends to 3,000km without changing WGS84 distance equations.

34 native tests, eight packaged transport checks, seven unlimited-fuel checks, northern compiled-solver cases, source-pixel ground holdouts, 121,565 source/stage file checks and ten manually reviewed final town captures passed. Four actual moving desktop flights had no frames over 50ms after the first ten seconds; this is not a physical VR cadence certification. ''' + '; '.join(timings) + '''.

Evidence: Saved/Validation/AllTowns-20261215/release.json. Previous major-city build retained in WindowsBuild-VR-Previous-Towns-20261215. Joystick calibration, session and graphics preferences copied with matching hashes. Unchanged cooked art plus fresh monolithic executable and verified loose data are recorded in binary-update.json. Simulator left closed.

Limits: generic facades/roofs, original cartographic ground outside existing imagery and visibly coarse new road/coast textures; not photogrammetry or exact every property. Source completeness/estimated heights remain explicit. Canadian measured terrain follows buildings/approach buffers, not all uninhabited Quebec. Mixed source vertical datums, chart curvature, two unsupported isolated offshore structures, two flagged bounded ground estimates and current physical headset/joystick acceptance remain open. Earlier bad administrative travel centers, exact-search collision, staging-metadata mismatch and pre-fix coast captures are preserved in the work evidence. Full FlightGear parity remains unclaimed.
'''
for name in ('START-HERE.md','WORK-2026-12-15-ALL-TOWNS.md'):
    with (D/name).open('a',encoding='utf-8') as f: f.write(entry)
with (D/'REGION.md').open('a',encoding='utf-8') as f:
    f.write('\n\nTown building coverage now queries complete six-state and Quebec administrative polygons. See TOWNS.md and Saved/Validation/AllTowns-20261215/release.json for 15.4million mapped parts, geographic limits, source datums and explicit exclusions. This is not full uninhabited Quebec terrain or exact every real property.\n')
print('Promoted package identity, requirements and handoff updated; parity statuses remain partial.')

