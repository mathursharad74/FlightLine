"""Start/stop/verify the explicit local-network content server. No AWS actions."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import argparse,json,os,subprocess,time,urllib.request,tempfile,datetime
from cache_service import Cache,digest,load_manifest,read_json,atomic_json,process_alive,is_lan_origin

ROOT=Path(__file__).resolve().parents[2];STATE=ROOT/'Saved/LANServer'

def request(url,method='GET',headers=None):
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    return opener.open(urllib.request.Request(url,method=method,headers=headers or {}),timeout=10)

def health(url):
    with request(url+'health.json') as r:return json.loads(r.read(4096))

def main(action,bind='192.168.1.5',port=8766,subnet='192.168.1.0/24'):
    STATE.mkdir(parents=True,exist_ok=True);base=f'http://{bind}:{port}/'
    if not is_lan_origin(base):raise ValueError('a literal private LAN IPv4 address is required')
    if action=='start':
        old=read_json(STATE/'server-status.json',{})
        if process_alive(old.get('pid')):
            try:
                if health(old['url'])['service']=='FlightlineLAN':print('Already running: '+old['url']);return
            except Exception:pass
        python=ROOT/'WindowsBuild-Cloud/Flightline/FdmRuntime/python/python.exe'
        env=os.environ.copy()
        for key in ['PYTHONHOME','PYTHONPATH']:env.pop(key,None)
        with (STATE/'server-console.log').open('a') as output:
            proc=subprocess.Popen([str(python),str(Path(__file__).with_name('lan_server.py')),'--bind',bind,'--port',str(port),'--subnet',subnet],cwd=ROOT,env=env,stdout=output,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,creationflags=0x08000200 if os.name=='nt' else 0)
        for _ in range(50):
            if proc.poll() is not None:raise RuntimeError('server exited; inspect Saved/LANServer/server-console.log')
            try:
                if health(base)['service']=='FlightlineLAN':print('LAN server running: '+base);return
            except Exception:pass
            time.sleep(.2)
        raise RuntimeError('server did not become ready')
    if action=='stop':
        old=read_json(STATE/'server-status.json',{})
        if not old.get('token'):print('No managed server recorded');return
        atomic_json(STATE/'stop-request.json',{'token':old['token']})
        for _ in range(30):
            if not process_alive(old.get('pid')):print('LAN server stopped');return
            time.sleep(.2)
        raise RuntimeError('owned server has not stopped; no unrelated process was terminated')
    if action=='status':
        print(json.dumps(health(base),indent=2));print(base);return
    manifest=ROOT/'CloudSceneryHost/cloud-manifest.json.gz';sha=digest(manifest);origin=base+'scenery/'+sha+'/'
    with request(origin+'cloud-manifest.json.gz') as r:
        import hashlib
        h=hashlib.sha256()
        while True:
            data=r.read(1024*1024)
            if not data:break
            h.update(data)
        if h.hexdigest()!=sha:raise ValueError('LAN manifest hash mismatch')
    m=load_manifest(manifest);ident=min(m['chunks'],key=lambda i:m['chunks'][i]['bytes'])
    with tempfile.TemporaryDirectory(prefix='flightline-lan-verify-') as folder:
        c=Cache(folder,m,origin,True,budget=256*1024*1024,allow_lan_http=True)
        if not c.fetch(ident):raise ValueError('real LAN cache transfer failed')
    proof={'schema':1,'origin':origin,'manifest_sha256':sha,'allow_lan_http':True,'scope':'private-LAN HTTP; verified from host PC only','verified_chunk':ident,'verified_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'other_pc_tested':False}
    atomic_json(STATE/'endpoint-verification.json',proof)
    if action=='verify-installer':
        release=json.loads((ROOT/'InstallerRelease-LAN/installer-release.json').read_text());url=base+'downloads/'+release['sha256']+'/Flightline-Setup.exe'
        with request(url,method='HEAD') as r:
            if int(r.headers['Content-Length'])!=release['bytes']:raise ValueError('installer HEAD size mismatch')
        with request(url,headers={'Range':'bytes=0-1023'}) as r:
            if r.status!=206 or len(r.read())!=1024:raise ValueError('installer resume/range contract failed')
        h=hashlib.sha256();count=0
        with request(url) as r:
            while True:
                data=r.read(1024*1024)
                if not data:break
                count+=len(data);h.update(data)
        if h.hexdigest()!=release['sha256'] or count!=release['bytes']:raise ValueError('complete LAN installer download hash mismatch')
        atomic_json(STATE/'installer-endpoint-verification.json',{'url':url,'bytes':count,'sha256':h.hexdigest(),'range_test':True,'complete_download_verified':True,'other_pc_tested':False})
    print('Verified LAN manifest and real cache download: '+origin)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['start','stop','status','verify','verify-installer']);p.add_argument('--bind',default='192.168.1.5');p.add_argument('--port',type=int,default=8766);p.add_argument('--subnet',default='192.168.1.0/24');a=p.parse_args();main(a.action,a.bind,a.port,a.subnet)
