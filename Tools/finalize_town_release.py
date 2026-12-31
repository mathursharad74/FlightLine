"""Assemble acceptance from actual packaged checks; run after GPU benchmarks."""
import hashlib, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'Saved/Validation/AllTowns-20261215'
BUILD = ROOT / 'WindowsBuild-Towns-Candidate'
def read(path):
    raw = path.read_bytes()
    return json.loads(raw.decode('utf-16' if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig'))
def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()
def check(name):
    result = read(OUT / name)
    assert result['passed'] is True, name
    return result

data = check('data-audit.json')
stage = check('staged-city-audit.json')
check('ground-source-holdouts.json')
check('northern-packaged-solver.json')
fuel = check('fuel.json')
native = read(OUT / 'native-tests.json')
assert native['succeeded'] == 34 and native['failed'] == 0 and native['succeededWithWarnings'] == 0
transport = read(OUT / 'transport.json')
assert transport['passed'] == transport['total'] == 8
menu = check('Menu/city-menu.json')
assert menu['selected_city_id'] == 4941935 and menu['city_choices'] == 16095
cases = read(ROOT / 'SourceAssets/RegionalTowns/acceptance-cases.json')['cases']
views = {}
for case in cases:
    name = case['label']
    view = read(OUT / 'Rendered' / (name + '.json'))
    assert view['pending_tiles'] == view['rejected_tiles'] == 0
    assert view['rendered_building_parts'] >= 50 and view['catalogue_centers'] == 16095
    views[name] = dict(view, image_sha256=sha(OUT / 'Rendered' / (name + '.png')))
far = str(next(c['id'] for c in cases if c['label'] == 'QC-Kangiqsujuaq'))
flights = {}
for name in ('NewYork', 'Montreal', 'Boston', far):
    flight = read(OUT / ('Flight-' + name) / 'unreal-live-flight-performance.json')
    assert flight['solver_ready'] and flight['distance_m'] > 5000
    assert not flight['hitches_over_50ms'], name
    assert flight['scenery_game_thread_work']['city_max_rendered_building_parts'] >= (50 if name == far else 2000)
    flights[name] = flight
exe = sha(BUILD / 'Flightline/Binaries/Win64/Flightline.exe')
assert exe == sha(ROOT / 'Binaries/Win64/Flightline.exe')
assert exe == read(OUT / 'binary-update.json')['exe_sha256'].lower()
release = dict(passed=True, scope='Six-state and Quebec mapped towns/rural buildings',
    build_sha256=exe, backend_sha256=sha(BUILD/'Flightline/FdmRuntime/backend.py'),
    geography_sha256=sha(BUILD/'Flightline/FdmRuntime/geography.py'),
    city_index_sha256=sha(BUILD/'Flightline/SceneryRuntime/RegionalCities/index.json'),
    shoreline_index_sha256=sha(BUILD/'Flightline/SceneryRuntime/RegionalCities/Ground/visuals-index.json'),
    settlement_entries=data['settlement_entries'], building_parts=data['building_parts'],
    native_tiles=data['native_tiles'], staged_files=stage['files'],
    native_tests=34, transport_tests=8, fuel_checks=len(fuel['checks']),
    city_menu=menu, reviewed_packaged_views=views, moving_flights=flights,
    visual_review='All ten final packaged captures and menu manually inspected. Generic facades and coarse new road/coast textures remain visible; no photorealism claim.',
    unsupported_offshore_structures=data['unsupported_offshore_structures'],
    performance_investigation=dict(
      initial_boston='Flight-Boston-Initial-Stutter/unreal-live-flight-performance.json',
      baseline='Baseline/Flight-Boston/unreal-live-flight-performance.json',
      diagnostic_trace='boston.utrace', profiler_source='https://dev.epicgames.com/community/learning/knowledge-base/lwx6/unreal-engine-unreal-insights-automated-trace-analysis-and-csv-export',
      disposition='Low-charge runs (Windows battery10%) had severe stalls in both candidate and old canonical. NoRT/NoLumen/GPUScene/priority experiments did not solve them and are not shipping changes. Later87% battery trace recorded no >50ms frames, followed by fresh unmodified acceptance flights. Cause not conclusively isolated; laptop power/thermal/background variability remains a limit. Failed artifacts retained. Trace wrapper exit-code failure retained despite native report normal completion.'),
    limitations=['Mapped source completeness is not guaranteed for every real property.',
      'Sixteen thousand catalogue entries include neighborhoods/hamlets, not municipalities.',
      'Two isolated offshore structures omitted; two bounded nearby-source ground estimates explicitly flagged.',
      'Six documented quick-travel overrides retain raw administrative catalogue markers.',
      'Source NAVD88/CGVD28 vertical datums retained; harmonization and curved Earth remain open.',
      'Quebec measured terrain follows mapped buildings and buffers, not all uninhabited province.',
      'Current physical Quest/joystick acceptance not repeated; desktop synthetic tests do not certify it.',
      'Earlier low-charge desktop runs stuttered in both builds; passing later runs do not guarantee hitch-free play under every power/background condition.',
      'Cooked art unchanged; latest compiled monolithic executable and verified loose metadata applied after baseline cook.'],
    binary_update=read(OUT/'binary-update.json'), rollback='WindowsBuild-VR-Previous-Towns-20261215')
for path in (OUT/'release.json', BUILD/'TOWNS-RELEASE.json'):
    path.write_text(json.dumps(release, indent=2, ensure_ascii=True)+'\n', encoding='utf-8')
print(json.dumps({k:release[k] for k in ('passed','build_sha256','building_parts','settlement_entries')}))
