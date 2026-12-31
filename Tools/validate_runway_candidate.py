"""Identity-bound runway renders and matched visible desktop flight checks."""
from pathlib import Path
import os,subprocess,json,shutil,hashlib,sys,time,argparse
from contextlib import nullcontext
parser=argparse.ArgumentParser();parser.add_argument("--views-only",action="store_true");parser.add_argument("--reuse-views",action="store_true");parser.add_argument("--assess-only",action="store_true");options=parser.parse_args()
R=Path(__file__).resolve().parents[1];O=R/'Saved/Validation/RunwayTexture-20261218'
sys.path.insert(0,str(R/'Tools/Scenery'))
from joystick_fixture import neutral_input
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):
    b=p.read_bytes();return json.loads(b.decode('utf-16' if b[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'))
def write(p,j):p.write_text(json.dumps(j,indent=2)+'\n',encoding='utf-8')
base=R/'WindowsBuild-VR-Candidate';candidate=R/'Saved/StagedBuilds/Windows'
assert read(O/'candidate-built.json')['cooked']
exe=candidate/'Flightline/Binaries/Win64/Flightline.exe'
assert sha(exe)==sha(R/'Binaries/Win64/Flightline.exe')
assets={p.name:sha(p) for p in (candidate/'Flightline/Content/Paks').iterdir() if p.is_file()}
assert assets['Flightline-Windows.ucas']!=sha(base/'Flightline/Content/Paks/Flightline-Windows.ucas'),'Stale cooked containers; new materials not packaged'
identity=dict(build_sha256=sha(exe),cooked_assets_sha256=assets)
write(O/'candidate-identity.json',identity)
protected={rel:(base/'Flightline/Saved'/rel).read_bytes() for rel in ['Controls/Logitech046D-C215-center.txt','Flightline/session-v1.json','Config/Windows/GameUserSettings.ini']}
env=os.environ.copy()
for k in ('PYTHONHOME','PYTHONPATH'):env.pop(k,None)
policy=read(R/'Saved/Validation/Offline/firewall-policy.json')
for b in (base,candidate):
    x=b/'Flightline/Binaries/Win64/Flightline.exe'
    assert any(v['installed'] and v['direction']=='Outbound' and Path(v['program'])==x for v in policy['rules'])
def launch(name,package,flags,artifact,images=()):
    folder=O/name;folder.mkdir(exist_ok=True);start=time.time()
    for rel,data in protected.items():
        p=package/'Flightline/Saved'/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
    args=[str(package/'Flightline/Binaries/Win64/Flightline.exe'),'-notraceserver','-nohmd','-FlightlineDesktop','-FlightlineFreeFlight','-unattended','-Windowed','-ResX=1280','-ResY=720','-ForceRes',f'-abslog={folder}/game.log',*flags]
    print('START',name,flush=True)
    try:
        with nullcontext():
            with (folder/'process.log').open('w',encoding='utf-8') as log:subprocess.run(args,cwd=os.environ['TEMP'],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=240,check=True)
        saved=package/'Flightline/Saved/Validation';p=saved/(artifact+'.json');assert p.stat().st_mtime>=start
        j=read(p);j['_qa_build_sha256']=sha(package/'Flightline/Binaries/Win64/Flightline.exe');j['_qa_assets_sha256']={p.name:sha(p) for p in (package/'Flightline/Content/Paks').iterdir() if p.is_file()};write(folder/'report.json',j)
        for image in images:
            p=saved/image;assert p.stat().st_mtime>=start;shutil.copy2(p,folder/image)
        text=(folder/'game.log').read_text(encoding='utf-8',errors='replace')
        assert not any(v in text for v in ('Fatal error:','Ensure condition failed:','Failed to compile Material','Failed to find object \'Material /Game/Flightline/Materials/M_Runway'))
        print('COMPLETE',name,flush=True);return j
    finally:
        for rel,data in protected.items():(package/'Flightline/Saved'/rel).write_bytes(data)

flights={}
# Same executable/data/resolution/pilot for both; only cooked containers differ.
# A persistent backup and finally restore prevent a failed test leaving old art staged.
paks=candidate/'Flightline/Content/Paks';kept=O/'VerifiedCandidateContainers';kept.mkdir(exist_ok=True)
for name,h in assets.items():
    p=kept/name
    if not p.exists():shutil.copy2(paks/name,p)
    assert sha(p)==h
if not options.views_only and not options.assess_only:
    try:
        for name,source in [('Flight-before',base/'Flightline/Content/Paks'),('Flight-after',kept)]:
            for file in assets:shutil.copy2(source/file,paks/file)
            j=launch(name,candidate,['-FlightlineStartCity=Boston','-FlightlineCityBenchmark','-FlightlineLiveFlightBenchmark','-FlightlineLiveFlightSeconds=120','-FlightlinePacedBenchmark','-FlightlineAutomationPilot'],'unreal-live-flight-performance')
            assert 'AUTOMATION_PILOT primary_axes=neutral' in (O/name/'game.log').read_text(encoding='utf-8',errors='replace')
            assert j['solver_ready'] and j['distance_m']>15000 and 4000<j['altitude_ft']<6000
            flights[name]=j
    finally:
        for file,h in assets.items():shutil.copy2(kept/file,paks/file);assert sha(paks/file)==h
if options.assess_only:
    for name in ('Flight-before','Flight-after'):
        flights[name]=read(O/name/'report.json');text=(O/name/'game.log').read_text(encoding='utf-8',errors='replace');assert 'AUTOMATION_PILOT primary_axes=neutral' in text and 'FlightlinePacedBenchmark' in text
if not options.reuse_views:
    j=launch('InputMap',candidate,['-RenderOffscreen','-FlightlineJoystickValidation','-FlightlineInputOwnershipQA'],'unreal-joystick',['joystick-status.png'])
    assert j['solver_ready'] and j['connected_samples']>100 and j['keyboard_interference_samples']>100 and j['maximum_axis_ownership_error']<.0001 and j['map_drawn_frames']>100
    views={}
    for name,flags in [('Runway-night',['-FlightlineStartCity=KBOS','-FlightlineAirportReview=KBOS','-FlightlineAirportReviewMiles=2','-FlightlineAirportReviewNight']),('Regional-day',['-FlightlineStartCity=KBTV','-FlightlineAirportReview=KBTV','-FlightlineAirportReviewMiles=.2'])]:
        j=launch(name,candidate,['-RenderOffscreen',*flags],'airport-review',['airport-review.png']);views[name]=j
    write(O/'views-results.json',dict(passed=True,**identity,views=list(views),input_ownership_passed=True))
else:
    old=read(O/'views-results.json');assert old['passed'] and old['build_sha256']==identity['build_sha256'] and old['cooked_assets_sha256']==assets;views=old['views']
if options.views_only:print('RUNWAY_VIEWS_COMPLETE',flush=True);sys.exit(0)
for name in ('Flight-before','Flight-after'):
    j=flights[name];w=j['wall_frame'];p=j.get('presentation',{});n=p.get('consecutive_intervals',0);held=p.get('held_refreshes',0)
    app=w['p95_ms']<=20 and w['p99_ms']<=25
    present=n>=max(1000,w['samples']*.5) and held/max(1,n+held)<=.005
    if name=='Flight-before':continue  # Baseline defects are evidence, not candidate acceptance.
    assert not j['hitches_over_50ms'] and j['r.VSync']==1 and j['t.MaxFPS']==0 and 15.5<=w['median_ms']<=18.5 and (app or present) and w['over_33.33ms']/w['samples']<=.005,(name,w,p)
ratios={k:flights['Flight-after']['wall_frame'][k]/flights['Flight-before']['wall_frame'][k] for k in ('median_ms','p95_ms','p99_ms')}
assert ratios['median_ms']<=1.05 and ratios['p95_ms']<=1.05 and ratios['p99_ms']<=1.10,ratios
for rel,data in protected.items():assert (base/'Flightline/Saved'/rel).read_bytes()==data
write(O/'automated-results.json',dict(passed=True,**identity,native_passed=read(O/'Native-Pilot/index.json')['succeeded'],flights={k:{v:j[v] for v in ['wall_frame','startup_wall_frame','gpu','game_thread_work','presentation','r.VSync','t.MaxFPS']} for k,j in flights.items()},baseline_hitches=flights['Flight-before']['hitches_over_50ms'],frame_ratios=ratios,input_ownership_passed=True,protected_sha256={k:hashlib.sha256(v).hexdigest() for k,v in protected.items()},views=list(views),automated_pilot='Explicit unattended neutral-primary-axis fixture, same executable and data for before/after; real USB ownership tested separately',physical_headset_tested=False,visual_review_pending=True))
print('RUNWAY_AUTOMATED_PASS',flush=True)
