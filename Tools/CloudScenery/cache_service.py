"""Optional scenery cache. Runs outside Unreal and JSBSim; stdlib only.

The immutable manifest is shipped locally. Network access requires explicit
enabled=True and a configured HTTPS origin. No listener or remote command API.
"""
from pathlib import Path, PurePosixPath
import os, sys, json, time, gzip, hashlib, zipfile, stat, urllib.request, urllib.parse
import threading, subprocess, argparse, ctypes,ipaddress

LIMIT=5_000_000_000
MAX_CHUNK=32*1024*1024
RESERVE=64*1024*1024
MAX_READY_FILES=60000
MAX_READY_JSON=4*1024*1024

def path_cost(names):return sum(len(json.dumps(n))+1 for n in names)

def safe_path(name):
    if not isinstance(name,str) or not name or len(name)>400 or '\\' in name or ':' in name or '%' in name or '\x00' in name:return False
    p=PurePosixPath(name)
    return not p.is_absolute() and all(x not in ('','..','.') for x in name.split('/')) and name.startswith('SceneryRuntime/')

def digest(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def atomic_json(p,value):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    raw=json.dumps(value,separators=(',',':'),allow_nan=False).encode()
    if len(raw)>8*1024*1024:raise ValueError('control document exceeds bound')
    tmp=p.with_suffix(p.suffix+'.tmp')
    with tmp.open('wb') as f:f.write(raw)
    # Unreal/Windows readers can briefly hold the old snapshot without delete
    # sharing. Retry here, in the separate controller, never in the game thread.
    for attempt in range(20):
        try:os.replace(tmp,p);break
        except PermissionError:
            if attempt==19:raise
            time.sleep(.01)

def read_json(p,default=None):
    try:
        p=Path(p)
        if p.stat().st_size>8*1024*1024:return default
        return json.loads(p.read_text(encoding='utf-8-sig'))
    except (OSError,ValueError):return default

def is_lan_origin(origin):
    try:
        u=urllib.parse.urlsplit(origin)
        if u.scheme!='http' or u.username or u.password or u.query or u.fragment:return False
        address=ipaddress.ip_address(u.hostname)
        return isinstance(address,ipaddress.IPv4Address) and (u.port is None or 1<=u.port<=65535) and any(address in ipaddress.ip_network(n) for n in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16'))
    except (ValueError,TypeError):return False

def settings_for_mode(settings,defaults,mode):
    result=dict(settings)
    # A pre-host preparation install can retain its blank settings on upgrade.
    # Explicitly choosing Cloud may use the new package's pinned host default;
    # Offline and an existing deliberately disabled/custom origin stay intact.
    if mode=='cloud' and not result.get('origin') and isinstance(defaults,dict) and defaults.get('schema')==1 and defaults.get('enabled') is True and defaults.get('manifest_sha256')==result.get('manifest_sha256') and isinstance(defaults.get('origin'),str):
        lan=defaults.get('allow_lan_http') is True and is_lan_origin(defaults['origin'])
        if defaults['origin'].startswith('https://') or lan:
            result.update(origin=defaults['origin'],enabled=True)
            if lan:result['allow_lan_http']=True
    return result

def validate_manifest(m):
    if m.get('schema')!=1 or not isinstance(m.get('files'),dict) or not isinstance(m.get('chunks'),dict):raise ValueError('invalid manifest schema')
    if len(m['files'])>500000 or len(m['chunks'])>100000:raise ValueError('manifest count exceeds bound')
    for path,f in m['files'].items():
        if not safe_path(path) or f.get('chunk') not in m['chunks'] or not isinstance(f.get('bytes'),int) or not 0<=f['bytes']<=MAX_CHUNK:raise ValueError('invalid scenery file')
        if len(f.get('sha256',''))!=64 or any(c not in '0123456789abcdef' for c in f['sha256']):raise ValueError('invalid hash')
    seen=set()
    for ident,c in m['chunks'].items():
        if len(ident)!=64 or any(x not in '0123456789abcdef' for x in ident):raise ValueError('invalid chunk identity')
        if c.get('url')!='chunks/'+ident+'.zip' or not 0<c.get('bytes',0)<=MAX_CHUNK or not 0<c.get('unpacked',0)<=MAX_CHUNK:raise ValueError('invalid chunk bounds')
        if not c.get('files') or len(c['files'])>4096:raise ValueError('invalid chunk members')
        total=0
        for path in c['files']:
            if path in seen or path not in m['files'] or m['files'][path]['chunk']!=ident:raise ValueError('inconsistent membership')
            seen.add(path);total+=m['files'][path]['bytes']
        if total!=c['unpacked']:raise ValueError('unpacked size mismatch')
    if seen!=set(m['files']):raise ValueError('unassigned file')
    for path in m.get('bootstrap',[]):
        if not safe_path(path) or path in m['files']:raise ValueError('invalid or overlapping bootstrap path')
    return m

def load_manifest(p):
    p=Path(p)
    if p.stat().st_size>80*1024*1024:raise ValueError('manifest compressed size exceeds bound')
    with (gzip.open(p,'rb') if p.suffix=='.gz' else p.open('rb')) as f:
        raw=f.read(128*1024*1024+1)
    if len(raw)>128*1024*1024:raise ValueError('manifest expansion exceeds bound')
    return validate_manifest(json.loads(raw))

class SameOriginRedirect(urllib.request.HTTPRedirectHandler):
    def __init__(self,origin):self.origin=urllib.parse.urlsplit(origin)
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        v=urllib.parse.urlsplit(newurl);o=self.origin
        if (v.scheme,v.hostname,v.port)!=(o.scheme,o.hostname,o.port):raise ValueError('cross-origin redirect rejected')
        return super().redirect_request(req,fp,code,msg,headers,newurl)

class InstallLock:
    def __init__(self,path):self.path=Path(path);self.file=None
    def __enter__(self):
        self.path.parent.mkdir(parents=True,exist_ok=True);self.file=self.path.open('a+b');self.file.seek(0)
        if self.path.stat().st_size==0:self.file.write(b'1');self.file.flush();self.file.seek(0)
        try:
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(self.file.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(self.file,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError:self.file.close();raise ValueError('another scenery client is already using this installation')
        return self
    def __exit__(self,*args):
        if self.file:self.file.close()

def process_alive(pid):
    if not isinstance(pid,int) or pid<=0:return False
    if os.name=='nt':
        from ctypes import wintypes
        api=ctypes.windll.kernel32
        api.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD]
        api.OpenProcess.restype=wintypes.HANDLE
        api.CloseHandle.argtypes=[wintypes.HANDLE]
        handle=api.OpenProcess(0x1000,False,pid)
        if handle:
            api.GetExitCodeProcess.argtypes=[wintypes.HANDLE,ctypes.POINTER(wintypes.DWORD)]
            code=wintypes.DWORD()
            try:return bool(api.GetExitCodeProcess(handle,ctypes.byref(code))) and code.value==259
            finally:api.CloseHandle(handle)
        return False
    try:os.kill(pid,0);return True
    except OSError:return False

class Cache:
    def __init__(self,root,manifest,origin='',enabled=False,budget=LIMIT,rate=2_000_000,allow_test_http=False,reserve=RESERVE,external_bytes=0,allow_lan_http=False):
        self.root=Path(root).resolve();self.m=validate_manifest(manifest);self.enabled=bool(enabled)
        self.external_bytes=max(0,int(external_bytes));self.budget=min(int(budget),LIMIT-self.external_bytes);self.rate=max(32768,min(int(rate),20_000_000));self.reserve=max(0,int(reserve))
        self.control=self.root/'.cloud';self.control.mkdir(parents=True,exist_ok=True)
        self.origin=origin.rstrip('/')+'/' if origin else '';self.allow_test_http=allow_test_http
        self.lan_http=bool(allow_lan_http and is_lan_origin(self.origin))
        if self.enabled:
            u=urllib.parse.urlsplit(self.origin)
            if not self.origin or u.username or u.password or u.query or u.fragment:raise ValueError('cloud origin not configured safely')
            if u.scheme!='https' and not self.lan_http and not(allow_test_http and u.scheme=='http' and u.hostname in ('127.0.0.1','localhost')):raise ValueError('HTTPS required; trusted private LAN HTTP needs explicit opt-in')
        self.cached={};self.absent=set();self.pins=set();self.demands=[];self.ready=set(manifest.get('bootstrap',[]))
        self.usage=0;self.ready_bytes=0;self.generation=0;self.seen_generation=-1;self.downloads=0;self.errors=0;self.message='offline' if not enabled else 'starting';self.stop=threading.Event();self.lock=threading.Lock();self.retry={};self.last_ledger=0;self.startup=True
        self._recover();self.startup=False;self.publish()

    def path(self,name):
        if not safe_path(name):raise ValueError('unsafe relative path')
        p=self.root.joinpath(*PurePosixPath(name).parts)
        p.resolve().relative_to(self.root)
        # Refuse symlink/reparse escapes before any write or deletion.
        for parent in [p,*p.parents]:
            if parent==self.root:break
            if parent.is_symlink():raise ValueError('symlink in cache path')
        return p

    def _recover(self):
        # Only cache-owned temporary data can be removed on recovery.
        for p in self.control.glob('*.part'):p.unlink(missing_ok=True)
        staging=self.control/'staging'
        if staging.exists():
            for p in sorted(staging.rglob('*'),reverse=True):
                p.resolve().relative_to(self.control.resolve())
                if p.is_symlink():raise ValueError('symlink in staging')
                if p.is_file():p.unlink()
                elif p.is_dir():p.rmdir()
        ledger=read_json(self.control/'ledger.json',{})
        for ident,stamp in ledger.get('chunks',{}).items():
            if ident not in self.m['chunks']:continue
            c=self.m['chunks'][ident]
            if all(self.path(n).is_file() and self.path(n).stat().st_size==self.m['files'][n]['bytes'] and digest(self.path(n))==self.m['files'][n]['sha256'] for n in c['files']):
                self.cached[ident]=float(stamp);self.ready.update(c['files'])
            else:
                for n in c['files']:self.path(n).unlink(missing_ok=True)
        journal=read_json(self.control/'transaction.json',{})
        interrupted=journal.get('chunk')
        if interrupted in self.m['chunks'] and interrupted not in self.cached:
            for name in self.m['chunks'][interrupted]['files']:self.path(name).unlink(missing_ok=True)
        (self.control/'transaction.json').unlink(missing_ok=True)
        self.ready_bytes=path_cost(self.ready)
        self.usage=sum(p.stat().st_size for p in self.root.rglob('*') if p.is_file() and not p.is_symlink())
        if not self.fits(0):
            self.evict(0)
        if not self.fits(0):raise ValueError('immutable core or unmanaged files exceed installation/control budget')

    def save(self):
        atomic_json(self.control/'ledger.json',{'schema':1,'chunks':self.cached})

    def publish(self):
        atomic_json(self.control/'state.json',dict(schema=1,generation=self.generation,ready=sorted(self.ready),absent=sorted(self.absent),message=self.message,downloads=self.downloads,errors=self.errors,managed_bytes=self.usage+self.external_bytes,budget_bytes=self.budget+self.external_bytes,enabled=self.enabled))

    def read_demands(self):
        d=read_json(self.control/'demands.json',{})
        now=time.time()
        if not isinstance(d,dict) or abs(now-d.get('updated',0))>10:
            self.pins=set();self.demands=[];self.seen_generation=-1;return
        observed=d.get('seen_generation',-1)
        self.seen_generation=observed if isinstance(observed,int) and 0<=observed<=self.generation else -1
        requests=d.get('requests',[])[:4096];leases=d.get('leases',[])[:20000]
        self.pins={n for n in leases if safe_path(n)};self.absent=set()
        order=[];absent_bytes=0
        for n in requests:
            if not safe_path(n):continue
            if n in self.ready:
                ident=self.m['files'].get(n,{}).get('chunk')
                if ident in self.cached:self.cached[ident]=now
            elif n not in self.m['files']:
                cost=path_cost([n])
                if absent_bytes+cost<=1024*1024:self.absent.add(n);absent_bytes+=cost
            else:order.append(n)
        self.pins.update(requests)
        self.demands=order

    def fits(self,needed,incoming_count=0,incoming_paths=0):
        return self.usage+needed+self.reserve<=self.budget and len(self.ready)+incoming_count<=MAX_READY_FILES and self.ready_bytes+incoming_paths<=MAX_READY_JSON

    def evict(self,needed,incoming_count=0,incoming_paths=0):
        for ident in sorted(self.cached,key=self.cached.get):
            if self.fits(needed,incoming_count,incoming_paths):return True
            c=self.m['chunks'][ident]
            if any(n in self.pins for n in c['files']):continue
            # Remove availability before deleting; native leases protect reads.
            for n in c['files']:
                if n in self.ready:self.ready.remove(n);self.ready_bytes-=path_cost([n])
            self.generation+=1;self.publish()
            # Explicit consumer acknowledgement closes the stale-ready/late-lease
            # race. No acknowledgement means no deletion while the game runs.
            if not self.startup:
                retiring_generation=self.generation;deadline=time.monotonic()+3
                while not self.stop.is_set() and time.monotonic()<deadline:
                    self.read_demands()
                    if self.seen_generation>=retiring_generation:break
                    self.stop.wait(.05)
                if self.seen_generation<retiring_generation or any(n in self.pins for n in c['files']):
                    self.ready_bytes+=path_cost(n for n in c['files'] if n not in self.ready);self.ready.update(c['files']);self.generation+=1;self.publish();continue
            ok=True
            for n in c['files']:
                p=self.path(n)
                try:
                    size=p.stat().st_size;p.unlink();self.usage-=size
                except FileNotFoundError:pass
                except OSError:ok=False
            if ok:self.cached.pop(ident,None)
        return self.fits(needed,incoming_count,incoming_paths)

    def fetch(self,ident):
        if not self.enabled:return False
        if ident in self.cached:return True
        c=self.m['chunks'][ident];needed=c['bytes']+c['unpacked']
        if not self.evict(needed,len(c['files']),path_cost(c['files'])):self.message='cache full: active data protected';self.publish();return False
        # One transfer runs under the installation lock. Avoid adding a 64-byte
        # hash to extracted paths: embedded Windows Python can hit MAX_PATH in
        # otherwise valid nested install locations. Identity stays in the
        # transaction record and all archive/member hashes remain verified.
        partial=self.control/(ident+'.part');staging=self.control/'staging'/'transfer';staging.mkdir(parents=True,exist_ok=True)
        atomic_json(self.control/'transaction.json',{'chunk':ident})
        started=time.monotonic();received=0;written=0;h=hashlib.sha256()
        committed=False
        try:
            url=urllib.parse.urljoin(self.origin,c['url']);request=urllib.request.Request(url,headers={'User-Agent':'Flightline-Scenery/1','Accept-Encoding':'identity'})
            handlers=[SameOriginRedirect(self.origin)]
            if self.lan_http:handlers.append(urllib.request.ProxyHandler({}))
            opener=urllib.request.build_opener(*handlers)
            with opener.open(request,timeout=5) as response,partial.open('wb') as f:
                final=urllib.parse.urlsplit(response.url);initial=urllib.parse.urlsplit(self.origin)
                if (final.scheme,final.hostname,final.port)!=(initial.scheme,initial.hostname,initial.port):raise ValueError('cross-origin redirect rejected')
                length=response.headers.get('Content-Length')
                if length is not None and int(length)!=c['bytes']:raise ValueError('unexpected content length')
                while not self.stop.is_set():
                    block=response.read(min(65536,c['bytes']-received+1))
                    if not block:break
                    received+=len(block)
                    if received>c['bytes']:raise ValueError('response exceeds reservation')
                    f.write(block);h.update(block)
                    wait=received/self.rate-(time.monotonic()-started)
                    if wait>0:self.stop.wait(wait)
            if self.stop.is_set():raise InterruptedError('stopped')
            if received!=c['bytes'] or h.hexdigest()!=ident:raise ValueError('chunk size/hash mismatch')
            with zipfile.ZipFile(partial) as z:
                infos=z.infolist()
                if len(infos)!=len(c['files']) or {i.filename for i in infos}!=set(c['files']):raise ValueError('unexpected archive members')
                for info in infos:
                    if not safe_path(info.filename) or stat.S_ISLNK(info.external_attr>>16) or info.flag_bits&1 or info.file_size!=self.m['files'][info.filename]['bytes']:raise ValueError('invalid archive member')
                    p=staging.joinpath(*PurePosixPath(info.filename).parts);p.parent.mkdir(parents=True,exist_ok=True);fh=hashlib.sha256();count=0
                    with z.open(info) as source,p.open('wb') as dest:
                        while True:
                            block=source.read(65536)
                            if not block:break
                            count+=len(block);written+=len(block)
                            if count>info.file_size or written>c['unpacked']:raise ValueError('archive exceeds reservation')
                            dest.write(block);fh.update(block)
                    if fh.hexdigest()!=self.m['files'][info.filename]['sha256']:raise ValueError('file hash mismatch')
            # All members verified before publication. Existing known files are not
            # overwritten while pinned; unready partial transactions stay invisible.
            for n in c['files']:
                dest=self.path(n);dest.parent.mkdir(parents=True,exist_ok=True)
                old=dest.stat().st_size if dest.exists() else 0
                os.replace(staging.joinpath(*PurePosixPath(n).parts),dest);self.usage+=self.m['files'][n]['bytes']-old
            self.cached[ident]=time.time();self.ready_bytes+=path_cost(n for n in c['files'] if n not in self.ready);self.ready.update(c['files']);self.generation+=1;self.downloads+=1;self.message='ready';self.save();self.publish();committed=True;return True
        finally:
            if not committed:
                self.cached.pop(ident,None)
                for n in c['files']:
                    if n in self.ready:self.ready.remove(n);self.ready_bytes-=path_cost([n])
                    p=self.path(n)
                    if p.exists():self.usage-=p.stat().st_size;p.unlink()
            partial.unlink(missing_ok=True)
            if staging.exists():
                for p in sorted(staging.rglob('*'),reverse=True):
                    if p.is_file():p.unlink(missing_ok=True)
                    elif p.is_dir():p.rmdir()
                staging.rmdir()
            (self.control/'transaction.json').unlink(missing_ok=True)

    def tick(self):
        self.read_demands()
        if time.monotonic()-self.last_ledger>30:
            # Account for engine/user-setting/log growth too. This scan is in the
            # low-priority service, never the Unreal game thread.
            self.usage=sum(p.stat().st_size for p in self.root.rglob('*') if p.is_file() and not p.is_symlink())
            self.last_ledger=time.monotonic()
            if not self.fits(0):self.evict(0)
        if not self.enabled:self.message='offline';self.publish();return
        for name in self.demands:
            ident=self.m['files'][name]['chunk']
            if time.monotonic()<self.retry.get(ident,0):continue
            try:self.fetch(ident)
            except Exception as e:
                if isinstance(e,InterruptedError) and self.stop.is_set():
                    self.message='stopped';self.publish();return
                self.errors+=1;self.message='download deferred: '+type(e).__name__;self.retry[ident]=time.monotonic()+min(30,2+self.errors*2)
                self.publish()
            break
        if not self.demands:self.publish()

    def run(self):
        if os.name=='nt':
            try:ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
            except Exception:pass
        while not self.stop.wait(.25):self.tick()
        self.save();self.publish()

def _launch_locked(config_path,extra=None,mode='offline'):
    config_path=Path(config_path).resolve();settings=json.loads(config_path.read_text(encoding='utf-8-sig'));root=config_path.parent
    last=read_json(root/'Flightline/.cloud/demands.json',{})
    if abs(time.time()-last.get('updated',0))<10 and process_alive(last.get('pid')):raise ValueError('the previous game is still running; exit it before changing cache mode')
    online=mode=='cloud'
    settings=settings_for_mode(settings,read_json(root/'cloud-host-default.json',{}),mode)
    if online and not settings.get('enabled'):raise ValueError('cloud origin not enabled: configure HTTPS hosting first, or use Launch-Offline.cmd for cached scenery')
    manifest=root/settings['manifest']
    if digest(manifest)!=settings['manifest_sha256']:raise ValueError('manifest identity mismatch')
    m=load_manifest(manifest);game=root/'Flightline/Binaries/Win64/Flightline.exe'
    outside=sum(p.stat().st_size for p in root.rglob('*') if p.is_file() and root/'Flightline' not in p.parents)
    cache=Cache(root/'Flightline',m,settings.get('origin',''),online,rate=settings.get('download_bytes_per_second',2_000_000),budget=min(LIMIT,int(settings.get('budget_bytes',LIMIT)))-outside,external_bytes=outside,allow_test_http=settings.get('allow_loopback_test_http',False),allow_lan_http=settings.get('allow_lan_http',False))
    failures=[]
    def controller():
        try:cache.run()
        except Exception as error:failures.append(error)
    thread=threading.Thread(target=controller,name='CloudSceneryCache',daemon=True);thread.start()
    env=os.environ.copy()
    for k in ('PYTHONHOME','PYTHONPATH'):env.pop(k,None)
    try:
        args=[str(game),'-FlightlineCloudScenery','-notraceserver','-FlightlineFreeFlight','-Windowed',*(extra or [])]
        # The downloader is deliberately below-normal priority. The game must
        # NOT inherit that process priority from this launcher.
        result=subprocess.run(args,cwd=os.environ.get('TEMP',str(root)),env=env,creationflags=0x20 if os.name=='nt' else 0)
    finally:cache.stop.set();thread.join(timeout=7)
    if failures:raise RuntimeError('cache controller failed: '+str(failures[0]))
    if thread.is_alive():raise RuntimeError('cache controller did not finish shutdown')
    return result.returncode

def launch(config_path,extra=None,mode='offline'):
    root=Path(config_path).resolve().parent
    with InstallLock(root/'Flightline/.cloud/launch.lock'):return _launch_locked(config_path,extra,mode)

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--config',required=True);a.add_argument('--mode',choices=['offline','cloud'],default='offline');a.add_argument('--game-arg',action='append',default=[]);n=a.parse_args()
    try:sys.exit(launch(n.config,n.game_arg,n.mode))
    except Exception as e:print('Cloud scenery could not start:',str(e));sys.exit(2)
