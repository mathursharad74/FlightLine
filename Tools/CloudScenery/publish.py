"""Build versioned scenery objects and a compact install, without uploading.

The existing offline installation is read-only. Chunk sizes bound download and
extraction memory/disk peaks. HTTPS hosting is configured separately by the user.
"""
from pathlib import Path
import os, json, hashlib, gzip, zipfile, shutil, argparse, sys, re
from concurrent.futures import ProcessPoolExecutor
from cache_service import digest, safe_path, MAX_CHUNK, LIMIT, atomic_json

PINNED={'index.json','terrain-quality.json','shoreline-index.json','visuals-index.json','landmarks.json','landcover-index.json','roads-index.json','water-index.json','bridges.json','bridges-index.json'}

def encode_batch(task):
    paths,game,publish=task;game=Path(game);publish=Path(publish);tmp=publish/('building-'+str(os.getpid())+'.zip');rows={};size=0
    with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
        for name in paths:
            p=Path(name);data=p.read_bytes();rel=p.relative_to(game).as_posix();rows[rel]={'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()};size+=len(data)
            z.writestr(rel,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=1)
    ident=digest(tmp);dest=publish/'chunks'/(ident+'.zip')
    if dest.exists():tmp.unlink()
    else:tmp.replace(dest)
    c={'url':'chunks/'+ident+'.zip','bytes':dest.stat().st_size,'unpacked':size,'files':list(rows)}
    if c['bytes']>MAX_CHUNK:raise ValueError('compressed chunk exceeds bound')
    return ident,c,{p:{**v,'chunk':ident} for p,v in rows.items()}

def build(offline,publish,install=None,chunk_bytes=8*1024*1024,runtime_exe=None):
    if install and (not runtime_exe or not Path(runtime_exe).is_file()):raise ValueError('compact packaging requires --runtime-exe from the validated cloud native build')
    offline=Path(offline).resolve();game=offline/'Flightline';publish=Path(publish).resolve();publish.mkdir(parents=True,exist_ok=True);(publish/'chunks').mkdir(exist_ok=True)
    if not 65536<=chunk_bytes<=16*1024*1024:raise ValueError('chunk size outside safe bounds')
    all_files=sorted(p for p in (game/'SceneryRuntime').rglob('*') if p.is_file())
    # Authoring provenance is retained in the source/offline package, not loaded
    # by the game. Do not allocate1.3GB of local cache to an unused audit archive.
    excluded=[p for p in all_files if p.name=='building-provenance.jsonl.gz']
    files=[p for p in all_files if p not in excluded]
    bootstrap=[];bulk=[]
    for p in files:
        rel=p.relative_to(game).as_posix()
        if not safe_path(rel):raise ValueError('invalid source path')
        metadata=p.name in PINNED or (p.suffix.lower() in {'.json','.geojson','.txt'} and not re.search(r'-?\d+_-?\d+',p.stem))
        (bootstrap if metadata else bulk).append(p)
    chunks={};entries={};batch=[];size=0;source_bytes=0;count=0
    allowed={p.relative_to(game).as_posix():p for p in bulk}
    checkpoint=publish/'catalog-checkpoint.jsonl'
    if checkpoint.exists():
        for line in checkpoint.read_text(encoding='utf-8').splitlines():
            try:
                row=json.loads(line);ident,c,rows=row['id'],row['chunk'],row['files'];archive=publish/'chunks'/(ident+'.zip')
                if archive.is_file() and all(n in allowed and allowed[n].stat().st_size==v['bytes'] for n,v in rows.items()):chunks[ident]=c;entries.update(rows)
            except (ValueError,OSError):continue
    # Recover completed immutable objects from an interrupted older publisher.
    # Existing source/offline data is never removed or rewritten.
    for archive in sorted((publish/'chunks').glob('*.zip')):
        ident=archive.stem
        if ident in chunks:continue
        rows={};unpacked=0
        if digest(archive)!=ident:raise ValueError('invalid existing publisher object')
        with zipfile.ZipFile(archive) as z:
            for info in z.infolist():
                if info.filename not in allowed or allowed[info.filename].stat().st_size!=info.file_size:raise ValueError('publisher source changed; use new destination')
                with z.open(info) as f:h=hashlib.file_digest(f,'sha256').hexdigest()
                rows[info.filename]={'bytes':info.file_size,'sha256':h,'chunk':ident};unpacked+=info.file_size
        c={'url':'chunks/'+ident+'.zip','bytes':archive.stat().st_size,'unpacked':unpacked,'files':list(rows)};chunks[ident]=c;entries.update(rows)
        with checkpoint.open('a',encoding='utf-8') as f:f.write(json.dumps({'id':ident,'chunk':c,'files':rows},separators=(',',':'))+'\n')
    print('RESUMED',len(chunks),'CHUNKS',len(entries),'FILES',flush=True)
    tasks=[]
    for p in bulk:
        n=p.stat().st_size
        if n>MAX_CHUNK:raise ValueError('source file too large: '+str(p))
        source_bytes+=n
        if p.relative_to(game).as_posix() in entries:continue
        if batch and(size+n>chunk_bytes or len(batch)>=256):tasks.append((batch,str(game),str(publish)));batch=[];size=0
        batch.append(str(p));size+=n
    if batch:tasks.append((batch,str(game),str(publish)))
    with ProcessPoolExecutor(max_workers=2) as pool:
        for ident,c,rows in pool.map(encode_batch,tasks,chunksize=1):
            chunks[ident]=c;entries.update(rows);count+=1
            with checkpoint.open('a',encoding='utf-8') as f:f.write(json.dumps({'id':ident,'chunk':c,'files':rows},separators=(',',':'))+'\n')
            if count%100==0:print('CHUNKS',len(chunks),'FILES',len(entries),flush=True)
    m={'schema':1,'files':entries,'chunks':chunks,'bootstrap':[p.relative_to(game).as_posix() for p in bootstrap],
       'description':'Original regional source derivatives. Heights/imagery/building bytes preserved; source licenses/notices remain applicable.'}
    manifest=publish/'cloud-manifest.json.gz'
    with manifest.open('wb') as f:
        with gzip.GzipFile(fileobj=f,mode='wb',mtime=0,compresslevel=5) as gz:gz.write(json.dumps(m,separators=(',',':')).encode())
    for notice in ('CREDITS.txt','NOTICES.txt','TERRAIN-COLOR.md','REGIONAL-SCENERY-README.md'):
        if (offline/notice).is_file():shutil.copy2(offline/notice,publish/notice)
    shutil.copy2(Path(__file__).with_name('HOSTING-GUIDE.md'),publish/'HOSTING-GUIDE.md')
    if install:
        install=Path(install).resolve()
        if install.exists() and any(install.iterdir()):raise ValueError('compact install destination must be new/empty')
        install.mkdir(parents=True,exist_ok=True)
        def ignore(base,names):
            return [n for n in names if n in {'SceneryRuntime','Saved'} or n.endswith('-RELEASE.json') or n.lower().endswith(('.pdb','.log','.tmp'))]
        shutil.copytree(offline,install,dirs_exist_ok=True,ignore=ignore)
        (install/'Flightline.exe').unlink(missing_ok=True)
        shutil.copy2(runtime_exe,install/'Flightline/Binaries/Win64/Flightline.exe')
        for p in bootstrap:
            dest=install/'Flightline'/p.relative_to(game);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
        shutil.copy2(manifest,install/'cloud-manifest.json.gz')
        images=sorted(n for n in entries if '/imagery/' in n or '/TerrainColor/tiles/' in n)
        atomic_json(install/'Flightline/cloud-source-images.json',{'images':images})
        scripts=install/'CloudScenery';scripts.mkdir(exist_ok=True);shutil.copy2(Path(__file__).parent/'cache_service.py',scripts/'cache_service.py')
        settings={'schema':1,'enabled':False,'origin':'','manifest':'cloud-manifest.json.gz','manifest_sha256':digest(manifest),'budget_bytes':LIMIT,'download_bytes_per_second':2_000_000}
        atomic_json(install/'cloud-settings.json',settings)
        for mode in ['Cloud','Offline']:
            (install/('Launch-'+mode+'.cmd')).write_text('@echo off\r\n"%~dp0Flightline\\FdmRuntime\\python\\python.exe" "%~dp0CloudScenery\\cache_service.py" --config "%~dp0cloud-settings.json" --mode '+mode.lower()+'\r\nif errorlevel 1 pause\r\n',encoding='utf-8')
        usage=sum(p.stat().st_size for p in install.rglob('*') if p.is_file())
        if usage>LIMIT-256*1024*1024:raise ValueError('compact core leaves insufficient cache budget')
        (install/'CLOUD-SCENERY-README.txt').write_text('Optional cloud scenery\n\nLaunch-Offline.cmd uses only the locally verified cache and never downloads. The original full offline installation is unchanged.\nLaunch-Cloud.cmd requires a configured HTTPS origin and enabled=true in cloud-settings.json. Upload the publisher folder to your chosen host separately; no upload or paid service is configured automatically.\nFull cloud installation budget:5,000,000,000 logical bytes including core, manifest, cache and transaction staging. The separate full offline copy and Windows/driver caches are excluded.\nDownload service runs outside Unreal/JSBSim and is bandwidth limited. Missing files are deferred, not synchronously downloaded by the renderer. Existing non-download VR stalls are not certified fixed.\n',encoding='utf-8')
    report={'source_files':len(files),'bootstrap_files':len(bootstrap),'bulk_files':len(entries),'chunks':len(chunks),'source_bytes':source_bytes,'hosting_bytes':sum(p.stat().st_size for p in publish.rglob('*') if p.is_file()),'manifest_sha256':digest(manifest),'excluded_authoring_records':[str(p.relative_to(game)) for p in excluded],'uploaded':False}
    atomic_json(publish/'PUBLISH-REPORT.json',report);print(json.dumps(report),flush=True);return m

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--offline',required=True);p.add_argument('--publish',required=True);p.add_argument('--install');p.add_argument('--runtime-exe');a=p.parse_args();build(a.offline,a.publish,a.install,runtime_exe=a.runtime_exe)
