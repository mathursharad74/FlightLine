"""Provision and exercise the compact client against local, explicitly enabled fixtures.

Never uploads data or changes the full offline installation. Production settings
are restored even when the test fails. Run after publish.py and the native build.
"""
from pathlib import Path
import argparse,functools,http.server,json,re,shutil,subprocess,threading,time
from cache_service import Cache,load_manifest,digest,atomic_json

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'Saved/Validation/CloudScenery-20261219'
PROTECTED=['Controls/Logitech046D-C215-center.txt','Flightline/session-v1.json','Config/Windows/GameUserSettings.ini']

class Host(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_GET(self):
        self.server.requests+=1
        if self.server.delay:time.sleep(self.server.delay)
        super().do_GET()

def run(kind,config,args):
    dest=OUT/kind;dest.mkdir(parents=True,exist_ok=True)
    began=time.time()
    command=[str(ROOT/'WindowsBuild-Cloud/Flightline/FdmRuntime/python/python.exe'),str(ROOT/'Tools/CloudScenery/cache_service.py'),'--config',str(config),'--mode','cloud' if kind=='SlowCloudFlight' else 'offline']
    command+=['--game-arg='+a for a in args]
    command+=['--game-arg=-abslog='+str(dest/'runtime.log')]
    with (dest/'launcher.log').open('w') as log:
        subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=300)
    validation=ROOT/'WindowsBuild-Cloud/Flightline/Saved/Validation'
    copied=[]
    for p in validation.glob('*'):
        if p.is_file() and p.stat().st_mtime>=began-1:
            shutil.copy2(p,dest/p.name);copied.append(p.name)
    if not copied:raise RuntimeError('no fresh packaged validation output: '+kind)
    return copied

def main(seed=False,flights=False,seconds=120):
    install=ROOT/'WindowsBuild-Cloud';game=install/'Flightline';offline=ROOT/'WindowsBuild-VR-Candidate/Flightline'
    OUT.mkdir(parents=True,exist_ok=True)
    shutil.copy2(ROOT/'Binaries/Win64/Flightline.exe',game/'Binaries/Win64/Flightline.exe')
    shutil.copy2(Path(__file__).with_name('cache_service.py'),install/'CloudScenery/cache_service.py')
    for n in PROTECTED:
        source=offline/'Saved'/n;dest=game/'Saved'/n
        if not dest.exists() and source.exists():dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,dest)
    catalog=load_manifest(install/'cloud-manifest.json.gz')
    atomic_json(game/'cloud-source-images.json',{'images':sorted(n for n in catalog['files'] if '/imagery/' in n or '/TerrainColor/tiles/' in n)})
    del catalog
    config=install/'cloud-settings.json';original=config.read_bytes();settings=json.loads(original)
    backups={n:(game/'Saved'/n).read_bytes() for n in PROTECTED if (game/'Saved'/n).exists()}
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Host,directory=str(ROOT/'CloudSceneryHost')))
    server.requests=0;server.delay=0
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    origin=f'http://127.0.0.1:{server.server_port}'
    results={'uploaded':False,'fixture':'loopback only','native_binary_sha256':digest(game/'Binaries/Win64/Flightline.exe')}
    try:
        if seed:
            m=load_manifest(install/'cloud-manifest.json.gz');selected=[]
            for n in m['files']:
                match=re.search(r'(-?\d+)_(-?\d+)',Path(n).stem)
                if not match:continue
                x,y=map(int,match.groups())
                if ('RegionalCities/Buildings/' in n and abs(x)<=4 and abs(y+1)<=4) or (any(p in n for p in ('Northeast/','RegionalCities/Ground/','TerrainColor/','CoastalSurfaces/')) and abs(x+569)<=1 and abs(y-338)<=1) or (any(p in n for p in ('Massachusetts/','Northeast/ma-vectors/')) and abs(x)<=2 and abs(y+1)<=2):selected.append(n)
            outside=sum(p.stat().st_size for p in install.rglob('*') if p.is_file() and game not in p.parents)
            c=Cache(game,m,origin,True,budget=5_000_000_000-outside,external_bytes=outside,allow_test_http=True,rate=20_000_000)
            ids=sorted({m['files'][n]['chunk'] for n in selected})
            for i,ident in enumerate(ids):
                if not c.fetch(ident):raise RuntimeError('starter cache reservation failed')
                if i%20==0:print('SEED',i+1,'/',len(ids),flush=True)
            c.save();results['starter']={'requested_files':len(selected),'chunks':len(ids),'verified_files':len(c.ready),'requests':server.requests}
            del c,m
        common=['-nohmd','-FlightlineDesktop','-unattended','-ResX=1280','-ResY=720','-ForceRes','-FlightlineCloudQA']
        before=server.requests
        results['offline_smoke_artifacts']=run('OfflineSmoke',config,common+['-FlightlineJoystickValidation','-FlightlineInputOwnershipQA'])
        smoke=json.loads((OUT/'OfflineSmoke/unreal-joystick.json').read_text(encoding='utf-8-sig'))
        results['solver_ready']=smoke.get('solver_ready',False)
        results['joystick_connected']=smoke.get('connected',False)
        results['axis_ownership_error']=smoke.get('maximum_axis_ownership_error')
        results['offline_terrain_tiles_drawn']=len(re.findall(r'REGIONAL_STREAM tile=',(OUT/'OfflineSmoke/runtime.log').read_text(errors='replace')))
        if not results['solver_ready'] or results['axis_ownership_error']!=0 or not results['offline_terrain_tiles_drawn']:raise RuntimeError('solver/input/actual terrain smoke failed')
        results['offline_http_requests']=server.requests-before
        if server.requests!=before:raise RuntimeError('offline test contacted fixture')
        if flights:
            bench=common+['-FlightlineLiveFlightBenchmark',f'-FlightlineLiveFlightSeconds={seconds}','-FlightlinePacedBenchmark','-FlightlineAutomationPilot']
            results['warm_artifacts']=run('WarmOfflineFlight',config,bench)
            settings.update(enabled=True,origin=origin,allow_loopback_test_http=True,download_bytes_per_second=500_000)
            atomic_json(config,settings);server.delay=.35;before=server.requests
            results['slow_cloud_artifacts']=run('SlowCloudFlight',config,bench)
            results['slow_cloud_http_requests']=server.requests-before
            if not results['slow_cloud_http_requests']:raise RuntimeError('cloud performance test had no download traffic')
            results['moving_flights']={}
            for name in ['WarmOfflineFlight','SlowCloudFlight']:
                report=json.loads((OUT/name/'unreal-live-flight-performance.json').read_text(encoding='utf-8-sig'))
                if not report['solver_ready'] or report['distance_m']<5000 or not 1000<report['altitude_ft']<20000:raise RuntimeError('moving flight/solver validation failed: '+name)
                results['moving_flights'][name]={k:report[k] for k in ['elapsed_seconds','distance_m','altitude_ft','wall_frame','gpu','game_thread_work','render_thread_work','rhi_thread_work']}
        results['logical_install_bytes']=sum(p.stat().st_size for p in install.rglob('*') if p.is_file())
        results['within_5GB']=results['logical_install_bytes']<=5_000_000_000
        if not results['within_5GB']:raise RuntimeError('installation budget exceeded')
    finally:
        config.write_bytes(original)
        for n,data in backups.items():(game/'Saved'/n).write_bytes(data)
        server.shutdown();server.server_close();thread.join()
        results['production_settings_restored']=config.read_bytes()==original
        results['protected_settings_restored']=all((game/'Saved'/n).read_bytes()==b for n,b in backups.items())
        atomic_json(OUT/'package-validation.json',results)
    print(json.dumps(results),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seed',action='store_true');p.add_argument('--flights',action='store_true');p.add_argument('--seconds',type=int,choices=range(30,181),default=120);a=p.parse_args();main(a.seed,a.flights,a.seconds)
