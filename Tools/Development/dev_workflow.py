"""Build/cook and update an owned local runtime without running an installer."""
from pathlib import Path
import argparse,datetime,json,os,shutil,subprocess,sys,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from backup_source import atomic_json,checked_copy,digest,no_link,read_json,safe_name
from configure_clone import OWNER,detect_engine,verify_clone
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CloudScenery'))
from cache_service import InstallLock,launch,process_alive

def fingerprint(root,engine,code=False):
    root=Path(root);files=[]
    if code:
        files.extend(p for p in (root/'Source').rglob('*') if p.is_file())
        files.extend((root/'FdmRuntime').glob('*.py'))
        files.extend(p for p in (root/'FdmRuntime/models').rglob('*') if p.is_file())
    else:
        for name in ['Content','Config','Build','Plugins']:
            files.extend(p for p in (root/name).rglob('*') if p.is_file() and not any(x in p.parts for x in ['Binaries','Intermediate','Saved']))
        files.append(root/'Flightline.uproject')
        files.extend((root/'Source').rglob('*.Build.cs'));files.extend((root/'Source').glob('*.Target.cs'))
    result={p.relative_to(root).as_posix():digest(p) for p in sorted(set(files))}
    if not code:result['@engine']=digest(Path(engine)/'Engine/Build/Build.version')
    return result

def protected(name):
    parts=Path(name).parts
    return any(p in {'Saved','.cloud','SceneryRuntime','__pycache__'} for p in parts) or Path(name).suffix.lower() in {'.pdb','.log','.tmp','.pyc'} or Path(name).name in {'cloud-settings.json','cloud-manifest.json.gz','cloud-source-images.json','.flightline-dev-runtime.json','dev-build.json'}

def owned_runtime(runtime):
    no_link(Path(runtime));runtime=Path(runtime).resolve()
    if read_json(runtime/'.flightline-dev-runtime.json').get('owner')!=OWNER:raise ValueError('runtime ownership mismatch')
    return runtime

def target_path(runtime,name):
    if not safe_name(name) or protected(name):raise ValueError('protected or unsafe runtime deployment path: '+name)
    p=runtime/name
    for item in [p,*p.parents]:
        if item==runtime:break
        no_link(item)
    p.resolve().relative_to(runtime)
    return p

def deploy(runtime,sources,previous,rollback):
    runtime=owned_runtime(runtime);rollback=Path(rollback)
    if rollback.exists() and any(rollback.iterdir()):raise ValueError('rollback directory must be new')
    records={}
    for name,source in sources.items():
        target_path(runtime,name);no_link(source)
        records[name]={'bytes':Path(source).stat().st_size,'sha256':digest(source)}
    for name in previous:target_path(runtime,name)
    changed=[n for n,r in records.items() if not (runtime/n).is_file() or (runtime/n).stat().st_size!=r['bytes'] or digest(runtime/n)!=r['sha256']]
    removed=[n for n in previous if n not in records]
    rollback.mkdir(parents=True,exist_ok=True);saved={};created=[];applied=[]
    # Back up only the existing payload paths touched by this transaction.
    for name in changed+removed:
        p=target_path(runtime,name)
        if p.exists():
            r={'bytes':p.stat().st_size,'sha256':digest(p)};out=rollback/'files'/name;out.parent.mkdir(parents=True,exist_ok=True);checked_copy(p,out,r);saved[name]=r
        else:created.append(name)
    atomic_json(rollback/'transaction.json',{'state':'PREPARED','saved':saved,'created':created})
    try:
        for name in changed:
            out=target_path(runtime,name);out.parent.mkdir(parents=True,exist_ok=True);temp=out.with_name(out.name+'.dev-stage')
            if temp.exists():raise ValueError('stale staged payload requires review: '+str(temp))
            try:checked_copy(sources[name],temp,records[name]);os.replace(temp,out);applied.append(name)
            finally:temp.unlink(missing_ok=True)
        for name in removed:
            target_path(runtime,name).unlink(missing_ok=True);applied.append(name)
        atomic_json(rollback/'transaction.json',{'state':'APPLIED','saved':saved,'created':created})
    except Exception:
        for name in reversed(applied):
            out=target_path(runtime,name)
            if name in saved:
                temp=out.with_name(out.name+'.dev-restore');temp.unlink(missing_ok=True)
                checked_copy(rollback/'files'/name,temp,saved[name]);os.replace(temp,out)
            else:out.unlink(missing_ok=True)
        atomic_json(rollback/'transaction.json',{'state':'ROLLED_BACK','saved':saved,'created':created})
        raise
    return records

def run_build(root,engine,arguments,log):
    env=os.environ.copy()
    for key in ['PYTHONHOME','PYTHONPATH']:env.pop(key,None)
    log.parent.mkdir(parents=True,exist_ok=True)
    print('Running '+str(arguments[0])+'; log: '+str(log),flush=True)
    with log.open('w',encoding='utf-8') as output:
        subprocess.run([str(x) for x in arguments],cwd=root,env=env,stdout=output,stderr=subprocess.STDOUT,check=True)

def build(root,force_cook=False):
    root=verify_clone(root);cfg=read_json(root/'dev-settings.json');runtime=owned_runtime(cfg['runtime'])
    if runtime.parent!=root:raise ValueError('development runtime must be inside this local clone')
    engine=detect_engine(cfg.get('engine_root'))
    if not engine:raise FileNotFoundError('Install Unreal5.8.3 and Visual Studio C++/Windows SDK; rerun Configure-Clone with --engine-root if needed')
    old=read_json(runtime/'dev-build.json') if (runtime/'dev-build.json').exists() else {}
    inputs=fingerprint(root,engine);code=fingerprint(root,engine,True)
    core_valid=bool(old) and all(target_path(runtime,n).is_file() and digest(runtime/n)==r['sha256'] for n,r in old.get('files',{}).items())
    cook=force_cook or not old or old.get('cooked_inputs')!=inputs or not core_valid
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f');work=root/'Saved/DevelopmentBuilds'/stamp;work.mkdir(parents=True)
    with InstallLock(runtime/'Flightline/.cloud/launch.lock'):
        demand=runtime/'Flightline/.cloud/demands.json'
        last=read_json(demand) if demand.exists() else {}
        if abs(time.time()-last.get('updated',0))<10 and process_alive(last.get('pid')):raise RuntimeError('Exit the running development game before building/deploying; no process was terminated')
        if cook:
            if (root/'SceneryRuntime').exists():raise ValueError('Compact development cook requires bulk SceneryRuntime outside the authoring checkout')
            run_build(root,engine,[Path(engine)/'Engine/Build/BatchFiles/Build.bat','FlightlineEditor','Win64','Development','-Project='+str(root/'Flightline.uproject'),'-WaitMutex','-NoUBA','-NoHotReloadFromIDE','-gather'],work/'editor-build.log')
            archive=work/'Archive'
            args=[Path(engine)/'Engine/Build/BatchFiles/RunUAT.bat','BuildCookRun','-project='+str(root/'Flightline.uproject'),'-noP4','-platform=Win64','-clientconfig=Development','-build','-cook','-stage','-pak','-archive','-archivedirectory='+str(archive),'-unattended','-utf8output','-nodebuginfo','-NoUBA','-AdditionalCookerOptions=-notraceserver']
            run_build(root,engine,args,work/'cook.log')
            staged=archive/'Windows'
            if not (staged/'Flightline/Binaries/Win64/Flightline.exe').is_file():raise ValueError('cooker did not produce the expected Windows layout')
            sources={p.relative_to(staged).as_posix():p for p in staged.rglob('*') if p.is_file() and not protected(p.relative_to(staged).as_posix())}
        else:
            args=[Path(engine)/'Engine/Build/BatchFiles/Build.bat','Flightline','Win64','Development','-Project='+str(root/'Flightline.uproject'),'-WaitMutex','-NoUBA','-NoHotReloadFromIDE','-gather']
            run_build(root,engine,args,work/'native-build.log')
            # Retain the exact cooked payload; refresh native and loose physics.
            sources={n:runtime/n for n in old['files'] if not n.startswith('Flightline/FdmRuntime/')}
            sources['Flightline/Binaries/Win64/Flightline.exe']=root/'Binaries/Win64/Flightline.exe'
        for p in (root/'FdmRuntime').rglob('*'):
            if p.is_file() and '__pycache__' not in p.parts and p.suffix.lower() not in {'.pyc','.log','.tmp'}:sources['Flightline/FdmRuntime/'+p.relative_to(root/'FdmRuntime').as_posix()]=p
        sources['Flightline/CREDITS.txt']=root/'CREDITS.txt'
        if fingerprint(root,engine)!=inputs or fingerprint(root,engine,True)!=code:raise RuntimeError('source changed during build; no runtime update performed')
        rollback=root/'Saved/DevelopmentRollback'/stamp
        files=deploy(runtime,sources,old.get('files',{}),rollback)
        result={'schema':1,'kind':'fresh-cook' if cook else 'code-only','cooked_inputs':inputs,'source_inputs':code,'files':files,'rollback':str(rollback),'native_sha256':digest(runtime/'Flightline/Binaries/Win64/Flightline.exe'),'gamepc_play_tested':False}
        atomic_json(runtime/'dev-build.json',result);atomic_json(work/'build-report.json',result)
        try:
            from backup_source import require_store
            atomic_json(require_store(cfg['backup_store'])/'clients'/cfg['backup_client']/'last-dev-build.json',{'native_sha256':result['native_sha256'],'kind':result['kind'],'local_report':str(work/'build-report.json'),'physical_VR_tested':False})
        except (OSError,KeyError,ValueError):print('Build succeeded locally; shared build receipt could not be written. Local report is retained.',flush=True)
    print('Development runtime updated: '+result['kind']+'. Run Tools\\Development\\Dev-Play.cmd. No installer was run.',flush=True)
    return result

def play(root,offline=False,vr=False,extra=None):
    root=verify_clone(root);cfg=read_json(root/'dev-settings.json');runtime=owned_runtime(cfg['runtime'])
    baseline=read_json(runtime/'dev-build.json');engine=detect_engine(cfg.get('engine_root'))
    if not engine or fingerprint(root,engine)!=baseline['cooked_inputs'] or fingerprint(root,engine,True)!=baseline['source_inputs']:raise RuntimeError('Source or engine changed since the last build; run Dev-Build.cmd first')
    if digest(runtime/'Flightline/Binaries/Win64/Flightline.exe')!=baseline['native_sha256']:raise ValueError('development executable differs from the verified build; rebuild before playing')
    args=['-vr'] if vr else ['-nohmd','-FlightlineDesktop']
    return launch(runtime/'cloud-settings.json',args+(extra or []),'offline' if offline else 'cloud')

def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='action',required=True)
    b=sub.add_parser('build');b.add_argument('--cook',action='store_true')
    r=sub.add_parser('play');r.add_argument('--offline',action='store_true');r.add_argument('--vr',action='store_true');r.add_argument('--game-arg',action='append',default=[])
    a=p.parse_args();root=Path(__file__).resolve().parents[2]
    if a.action=='build':build(root,a.cook)
    else:sys.exit(play(root,a.offline,a.vr,a.game_arg))

if __name__=='__main__':main()
