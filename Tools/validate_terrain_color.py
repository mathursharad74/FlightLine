"""Test the new offline terrain colors using unchanged cooked regional assets."""
from pathlib import Path
import argparse, hashlib, json, os, shutil, subprocess, sys, time
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'Tools/Scenery'))
from joystick_fixture import neutral_input

def read(p):
    b=p.read_bytes();return json.loads(b.decode('utf-16' if b[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,j):p.write_text(json.dumps(j,indent=2)+'\n',encoding='utf-8')

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--label',default='DetailPreserved');args=parser.parse_args()
    assert args.label and Path(args.label).name==args.label and args.label not in ('.','..')
    evidence=R/'Saved/Validation/TerrainColor-20261217';out=evidence/args.label;out.mkdir(parents=True,exist_ok=True)
    base=R/'WindowsBuild-VR-Candidate';b=R/'Saved/StagedBuilds/Windows';exe=b/'Flightline/Binaries/Win64/Flightline.exe'
    assert read(evidence/'data-audit.json')['passed']
    index=R/'SceneryRuntime/TerrainColor/index.json'
    assert read(evidence/'data-audit.json')['index_sha256']==sha(index)
    assets={}
    for p in (base/'Flightline/Content/Paks').iterdir():
        if p.is_file():assert sha(p)==sha(b/'Flightline/Content/Paks'/p.name);assets[p.name]=sha(p)
    shutil.copytree(R/'SceneryRuntime/TerrainColor',b/'Flightline/SceneryRuntime/TerrainColor',dirs_exist_ok=True)
    assert sha(index)==sha(b/'Flightline/SceneryRuntime/TerrainColor/index.json')
    temp=exe.with_suffix('.terrain-stage');shutil.copy2(R/'Binaries/Win64/Flightline.exe',temp);temp.replace(exe)
    for rel in ['Controls/Logitech046D-C215-center.txt','Flightline/session-v1.json','Config/Windows/GameUserSettings.ini']:
        p=b/'Flightline/Saved'/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(base/'Flightline/Saved'/rel,p)
    policy=read(R/'Saved/Validation/Offline/firewall-policy.json')
    assert any(x['installed'] and x['direction']=='Outbound' and Path(x['program'])==exe for x in policy['rules'])
    env=os.environ.copy()
    for v in ('PYTHONPATH','PYTHONHOME'):env.pop(v,None)
    native=out/'Native';native.mkdir(exist_ok=True);start=time.time()
    editor=Path('C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe')
    with (native/'process.log').open('w') as log:
        subprocess.run([str(editor),str(R/'Flightline.uproject'),'-unattended','-nop4','-notraceserver','-DPCVars=HomeScreen.EnableHomeScreen=0','-nohmd','-NullRHI','-nosound','-ExecCmds=Automation RunTests Flightline','-TestExit=Automation Test Queue Empty',f'-ReportExportPath={native}',f'-abslog={native}/native.log'],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=500,check=True)
    assert (native/'index.json').stat().st_mtime>=start
    n=read(native/'index.json');assert n['failed']==0 and n['succeeded']>=39
    assert any(t['fullTestPath']=='Flightline.Terrain.SatelliteColor' and t['state']=='Success' for t in n['tests'])
    print('TERRAIN_COLOR_NATIVE',n['succeeded'],flush=True)
    results=[]
    def run(name,args,artifact,flight=False):
        folder=out/name;folder.mkdir(exist_ok=True);start=time.time()
        print('TERRAIN_COLOR_TEST',name,flush=True)
        command=[str(exe),'-notraceserver','-nohmd','-FlightlineDesktop','-FlightlineFreeFlight','-RenderOffscreen','-unattended','-Windowed','-ResX=1600','-ResY=900','-ForceRes',f'-abslog={folder}/game.log',*args]
        from contextlib import nullcontext
        with neutral_input(b,folder) if flight else nullcontext():
            with (folder/'process.log').open('w') as log:
                subprocess.run(command,cwd=os.environ.get('TEMP',str(R)),env=env,stdout=log,stderr=subprocess.STDOUT,timeout=240,check=True)
        saved=b/'Flightline/Saved/Validation'
        p=saved/(artifact+'.json');assert p.stat().st_mtime>=start
        j=read(p);shutil.copy2(p,folder/'report.json')
        if not flight:
            p=saved/(artifact+'.png');assert p.stat().st_mtime>=start;shutil.copy2(p,folder/'view.png')
        log=(folder/'game.log').read_text(encoding='utf-8',errors='replace')
        assert not any(x in log for x in ('Fatal error:','Ensure condition failed:','Failed to compile Material'))
        if '-FlightlineLegacyTerrainColor' not in args:assert 'nasa_tiles=0' not in log and 'TERRAIN_COLOR massgis_tiles=' in log
        results.append(dict(case=name,report_sha256=sha(folder/'report.json')))
        return j
    for name,args,artifact in [
        ('Toronto-before',['-FlightlineStartCity=Toronto','-FlightlineCityReview','-FlightlineLegacyTerrainColor'],'city-review'),
        ('Toronto-after',['-FlightlineStartCity=Toronto','-FlightlineCityReview'],'city-review'),
        ('Boston-after',['-FlightlineStartCity=Boston','-FlightlineCityReview'],'city-review'),
        ('Mansfield-after',['-FlightlineStartRegion=Mansfield','-FlightlineRegionalValidation','-FlightlineWaitForTerrain'],'region-Mansfield')]:
        j=run(name,args,artifact)
        assert j.get('streaming_settled',j.get('pending_tiles')==0),name
    flights={}
    for name,city,legacy in [('Flight-Boston-before','Boston',True),('Flight-Boston-after','Boston',False),('Flight-Toronto-after','Toronto',False)]:
        args=[f'-FlightlineStartCity={city}','-FlightlineCityBenchmark','-FlightlineLiveFlightBenchmark','-FlightlineLiveFlightSeconds=60']
        if legacy:args.append('-FlightlineLegacyTerrainColor')
        j=run(name,args,'unreal-live-flight-performance',True)
        assert j['solver_ready'] and j['distance_m']>8000 and 4000<=j['altitude_ft']<=6000 and not j['hitches_over_50ms'],name
        flights[name]=j['wall_frame']
    ratios={k:flights['Flight-Boston-after'][k]/flights['Flight-Boston-before'][k] for k in ('median_ms','p95_ms','p99_ms')}
    assert ratios['median_ms']<=1.05 and ratios['p95_ms']<=1.05 and ratios['p99_ms']<=1.10,ratios
    write(out/'automated-results.json',dict(passed=True,build_sha256=sha(exe),index_sha256=sha(index),cooked_assets_sha256=assets,native_succeeded=n['succeeded'],cases=results,flights=flights,boston_ratios=ratios,visual_review_pending=True,headset_tested=False))
    print('TERRAIN_COLOR_AUTOMATED_PASS',json.dumps(ratios),flush=True)
if __name__=='__main__':main()
