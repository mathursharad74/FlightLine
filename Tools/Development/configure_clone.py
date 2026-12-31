"""Connect an existing local Git clone to the LAN cache and versioned backups."""
from pathlib import Path
import argparse,json,os,re,socket,subprocess,sys,tempfile,urllib.request
sys.path.insert(0,str(Path(__file__).resolve().parent))
from backup_source import atomic_json,checked_copy,digest,no_link,read_json,safe_name,snapshot,object_path,require_store
from gamepc_tools import find_git,preflight
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CloudScenery'))
from cache_service import Cache,InstallLock,is_lan_origin,load_manifest

REPO='https://github.com/mathursharad74/FlightLine'
OWNER='Flightline-local-development-runtime-v1'

def detect_engine(explicit=None):
    candidates=[]
    if explicit:candidates.append(Path(explicit))
    if os.environ.get('UE_ROOT'):candidates.append(Path(os.environ['UE_ROOT']))
    candidates.append(Path('C:/Program Files/Epic Games/UE_5.8'))
    if os.name=='nt':
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'SOFTWARE\EpicGames\Unreal Engine\5.8') as key:candidates.append(Path(winreg.QueryValueEx(key,'InstalledDirectory')[0]))
        except OSError:pass
    for engine in candidates:
        if (engine/'Engine/Build/BatchFiles/Build.bat').is_file():
            v=read_json(engine/'Engine/Build/Build.version')
            if (v.get('MajorVersion'),v.get('MinorVersion'),v.get('PatchVersion'))!=(5,8,3):
                if explicit:raise ValueError('Use the matching Unreal5.8.3 engine; no automatic engine upgrade')
                continue
            return str(engine.resolve())
    return None

def verify_clone(root):
    root=Path(root).resolve();no_link(root)
    if str(root).startswith('\\\\') or not (root/'Flightline.uproject').is_file():raise ValueError('run in the local FlightLine clone')
    if len(str(root))>100:raise ValueError('use a shorter local clone path for Unreal builds')
    origin=subprocess.check_output([find_git(),'-C',str(root),'remote','get-url','origin'],text=True).strip().lower().removesuffix('.git').rstrip('/')
    if origin not in (REPO.lower(),'git@github.com:mathursharad74/flightline'):raise ValueError('clone origin is not the selected FlightLine repository')
    return root

def starter_chunks(manifest):
    chosen=set()
    for name,row in manifest['files'].items():
        match=re.search(r'(-?\d+)_(-?\d+)',Path(name).stem)
        if not match:continue
        x,y=map(int,match.groups())
        if ('RegionalCities/Buildings/' in name and abs(x)<=4 and abs(y+1)<=4) or (any(t in name for t in ('Northeast/','RegionalCities/Ground/','TerrainColor/','CoastalSurfaces/')) and abs(x+569)<=1 and abs(y-338)<=1) or (any(t in name for t in ('Massachusetts/','Northeast/ma-vectors/')) and abs(x)<=2 and abs(y+1)<=2):chosen.add(row['chunk'])
    return sorted(chosen)

def provision(root,spec,warm=False):
    root=Path(root).resolve();seed=Path(spec['seed_share']);receipt=seed/'runtime-seed.json'
    if not is_lan_origin(spec['service_url']):raise ValueError('only the explicit trusted-LAN HTTP service is configured')
    if digest(receipt)!=spec['seed_receipt_sha256']:raise ValueError('shared runtime receipt does not match Git-pinned hash')
    data=read_json(receipt)
    if data.get('schema')!=1 or data.get('dataset_sha256')!=spec['manifest_sha256'] or len(data['files'])>100 or data['bytes']>250_000_000:raise ValueError('unexpected runtime bootstrap')
    for name,r in data['files'].items():
        if not safe_name(name) or not (name=='cloud-manifest.json.gz' or name=='Flightline/cloud-source-images.json' or name.startswith('Flightline/SceneryRuntime/')):raise ValueError('unexpected bootstrap path')
        if not isinstance(r['bytes'],int) or r['bytes']<0 or not re.fullmatch('[0-9a-f]{64}',r['sha256']):raise ValueError('invalid bootstrap record')
    runtime=root/'DevRuntime';no_link(runtime);marker=runtime/'.flightline-dev-runtime.json'
    if runtime.exists() and any(runtime.iterdir()) and not marker.is_file():raise ValueError('DevRuntime is not an owned development runtime; no files replaced')
    if marker.exists() and read_json(marker).get('owner')!=OWNER:raise ValueError('runtime ownership mismatch')
    runtime.mkdir(exist_ok=True);atomic_json(marker,{'owner':OWNER,'schema':1})
    for name,r in data['files'].items():
        source=seed/name;target=runtime/name;target.parent.mkdir(parents=True,exist_ok=True);no_link(source);no_link(target)
        for parent in target.parents:
            if parent==runtime:break
            no_link(parent)
        if target.exists():
            if target.stat().st_size!=r['bytes'] or digest(target)!=r['sha256']:raise ValueError('local immutable bootstrap differs; existing data preserved: '+name)
        else:checked_copy(source,target,r)
    manifest=runtime/'cloud-manifest.json.gz'
    if digest(manifest)!=spec['manifest_sha256']:raise ValueError('dataset identity mismatch')
    m=load_manifest(manifest)
    for name in m['bootstrap']:
        if 'Flightline/'+name not in data['files']:raise ValueError('bootstrap metadata missing from seed')
    base=spec['service_url'].rstrip('/')+'/'
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(base+'health.json',timeout=10) as response:health=json.loads(response.read(4096))
    if health.get('service')!='FlightlineLAN' or health.get('manifest_sha256')!=spec['manifest_sha256']:raise ValueError('LAN service is not the pinned dataset')
    config=runtime/'cloud-settings.json'
    had_settings=config.exists()
    settings={'schema':1,'enabled':True,'origin':base+'scenery/'+spec['manifest_sha256']+'/','manifest':'cloud-manifest.json.gz','manifest_sha256':spec['manifest_sha256'],'allow_lan_http':True,'budget_bytes':5_000_000_000,'download_bytes_per_second':2_000_000}
    if config.exists():
        old=read_json(config)
        if old.get('manifest_sha256')!=settings['manifest_sha256']:raise ValueError('existing runtime uses a different dataset')
        settings=old # Preserve explicit offline/custom rate/origin preferences.
    else:atomic_json(config,settings)
    game=runtime/'Flightline';outside=sum(p.stat().st_size for p in runtime.rglob('*') if p.is_file() and game not in p.parents)
    with InstallLock(game/'.cloud/launch.lock'):
        cache=Cache(game,m,base+'scenery/'+spec['manifest_sha256']+'/',True,budget=5_000_000_000-outside,external_bytes=outside,rate=20_000_000,allow_lan_http=True)
        ids=starter_chunks(m) if warm else [min(m['chunks'],key=lambda k:m['chunks'][k]['bytes'])]
        for i,ident in enumerate(ids):
            if not cache.fetch(ident):raise RuntimeError('runtime seed/cache budget could not reserve a chunk')
            if i%10==0:print('Verified scenery chunks '+str(i+1)+' / '+str(len(ids)),flush=True)
        cache.save()
    return {'runtime':str(runtime),'bootstrap_files':len(data['files']),'verified_chunks':len(ids),'settings_preserved':had_settings}

def configure(root,spec,engine=None,warm=False,register_task=True):
    root=verify_clone(root);settings=root/'dev-settings.json'
    cfg=read_json(settings) if settings.exists() else {'schema':1,'workspace':str(root),'backup_store':spec['backup_store'],'backup_client':socket.gethostname(),'bulk_assets':spec['bulk_assets'],'scenery_url':spec['service_url']}
    if Path(cfg['workspace']).resolve()!=root:raise ValueError('existing settings belong to another workspace')
    detected=detect_engine(engine or cfg.get('engine_root'))
    if engine and not detected:raise FileNotFoundError('matching UE5.8.3 engine was not found')
    cfg['engine_root']=detected;cfg['runtime']=str(root/'DevRuntime');cfg['configuration_kind']='git-clone'
    print('Verifying source and scenery shares. If access fails, open the source share in Windows File Explorer and sign in there.',flush=True)
    if not Path(spec['bulk_assets']).is_dir():raise PermissionError('Cannot access the read-only FlightlineAssets share; sign in to the storage host through Windows File Explorer first')
    runtime=provision(root,spec,warm)
    atomic_json(settings,cfg)
    print('Checking versioned backup and recovery; this may take several minutes.',flush=True)
    proof=snapshot(root,cfg['backup_store'],cfg['backup_client']);record=read_json(proof['snapshot'])['files']['Flightline.uproject']
    with tempfile.TemporaryDirectory(prefix='flightline-clone-restore-') as tmp:
        target=Path(tmp)/'Flightline.uproject';checked_copy(object_path(require_store(cfg['backup_store']),record['sha256']),target,record)
        if digest(target)!=digest(root/'Flightline.uproject'):raise ValueError('backup recovery differs')
    tools=preflight(root,detected)
    report={'clone_source_preserved':True,'runtime':runtime,'backup':proof,'project_file_restore_verified':True,'assets_share_accessible':True,'engine_root':detected,'toolchain':tools,'scheduled_task_installed':False,'target_pc':socket.gethostname(),'build_tested':False,'physical_VR_tested':False}
    path=root/'Saved/DevelopmentStorage/clone-setup-proof.json';atomic_json(path,report)
    remote_proof=require_store(cfg['backup_store'])/'clients'/cfg['backup_client']/'clone-setup-proof.json'
    atomic_json(remote_proof,report)
    if register_task:
        from gamepc_task import install
        install(root);report['scheduled_task_installed']=True;atomic_json(path,report);atomic_json(remote_proof,report)
    print(json.dumps(report,indent=2))
    if not tools['build_prerequisites_detected']:print('Storage is connected, but build tools were not fully detected. Install matching Unreal5.8.3 and Visual Studio2022 C++/Windows SDK, then rerun Configure-Clone.cmd.',flush=True)
    return report

def main():
    p=argparse.ArgumentParser();p.add_argument('--engine-root');p.add_argument('--warm-start',action='store_true');p.add_argument('--no-task',action='store_true');a=p.parse_args()
    if socket.gethostname().lower()=='bose-lenovo-tst':raise ValueError('run this on gamePC inside its Git clone; this is the storage host')
    configure(Path(__file__).resolve().parents[2],read_json(Path(__file__).with_name('lan-runtime.json')),a.engine_root,a.warm_start,not a.no_task)

if __name__=='__main__':main()
