"""Read-only LAN delivery for the known installer and pinned scenery objects.
No directory serving, uploads, remote administration or arbitrary file routes.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import argparse,hashlib,html,http.server,ipaddress,json,logging,logging.handlers,os,re,threading,urllib.parse,secrets,datetime
from cache_service import digest,load_manifest,read_json,atomic_json

ROOT=Path(__file__).resolve().parents[2]

class Content:
    def __init__(self,host,release):
        self.host=Path(host).resolve();self.release=Path(release).resolve()
        self.manifest=self.host/'cloud-manifest.json.gz';self.manifest_sha=digest(self.manifest)
        m=load_manifest(self.manifest);self.chunks={i:c['bytes'] for i,c in m['chunks'].items()}
    def installer(self):
        r=read_json(self.release/'installer-release.json',{})
        p=self.release/'Flightline-Setup.exe'
        if not re.fullmatch('[a-f0-9]{64}',str(r.get('sha256',''))) or not p.is_file() or p.stat().st_size!=r.get('bytes'):return None
        return r
    def resolve(self,path):
        prefix='/scenery/'+self.manifest_sha+'/'
        if path==prefix+'cloud-manifest.json.gz':return self.manifest,'application/gzip',self.manifest_sha,False,self.host
        if path.startswith(prefix+'chunks/'):
            match=re.fullmatch(re.escape(prefix)+r'chunks/([a-f0-9]{64})\.zip',path)
            if match and match[1] in self.chunks:
                p=self.host/'chunks'/(match[1]+'.zip')
                if p.is_file() and p.stat().st_size==self.chunks[match[1]]:return p,'application/zip',match[1],False,self.host
        r=self.installer()
        if r:
            base='/downloads/'+r['sha256']+'/'
            if path==base+'Flightline-Setup.exe':return self.release/'Flightline-Setup.exe','application/octet-stream',r['sha256'],True,self.release
            if path==base+'Flightline-Setup.exe.sha256':return self.release/'Flightline-Setup.exe.sha256','text/plain; charset=utf-8',None,False,self.release
        return None

class Server(http.server.ThreadingHTTPServer):
    daemon_threads=True
    allow_reuse_address=True
    def __init__(self,address,content,subnet):
        self.content=content;self.subnet=ipaddress.ip_network(subnet);self.transfers=threading.BoundedSemaphore(4)
        super().__init__(address,Handler)
    def verify_request(self,request,address):
        try:return ipaddress.ip_address(address[0]) in self.subnet
        except ValueError:return False

class Handler(http.server.BaseHTTPRequestHandler):
    server_version='FlightlineLAN/1.0';sys_version=''
    def log_message(self,fmt,*args):logging.info('%s %s',self.client_address[0],fmt%args)
    def send_headers(self,status,length,kind,etag=None,immutable=False):
        self.send_response(status);self.send_header('Content-Length',str(length));self.send_header('Content-Type',kind)
        self.send_header('X-Content-Type-Options','nosniff');self.send_header('Cache-Control','public, max-age=31536000, immutable' if immutable else 'no-store')
        if etag:self.send_header('ETag','"'+etag+'"')
    def page(self,body,status=200,kind='text/html; charset=utf-8'):
        data=body.encode('utf-8');self.send_headers(status,len(data),kind)
        self.send_header('Content-Security-Policy',"default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers()
        if self.command!='HEAD':self.wfile.write(data)
    def do_HEAD(self):self.do_GET()
    def do_POST(self):self.page('Read-only server',405,'text/plain')
    do_PUT=do_POST;do_DELETE=do_POST;do_PATCH=do_POST
    def do_GET(self):
        try:self.serve()
        except (BrokenPipeError,ConnectionResetError,TimeoutError):pass
    def serve(self):
        self.connection.settimeout(30)
        u=urllib.parse.urlsplit(self.path)
        expected=self.server.server_address[0]+':'+str(self.server.server_address[1])
        if self.headers.get('Host','')!=expected:return self.page('Unexpected host',400,'text/plain')
        if u.scheme or u.netloc or u.query or '%' in u.path or '\\' in u.path or '..' in u.path:return self.page('Invalid path',400,'text/plain')
        c=self.server.content
        if u.path in ('/','/downloads/','/downloads/index.html'):
            r=c.installer()
            link='<p>The LAN installer is being prepared. Refresh this page after the build finishes.</p>'
            if r:
                href='/downloads/'+r['sha256']+'/Flightline-Setup.exe'
                link='<p><a download href="'+href+'">Download Flightline Setup</a> ('+str(round(r['bytes']/1e9,2))+' GB)</p><p>SHA-256: <code>'+r['sha256']+'</code></p>'
            return self.page('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Flightline LAN Downloads</title><body style="font:18px/1.6 system-ui;max-width:850px;margin:60px auto;padding:20px"><h1>Flightline LAN Downloads</h1>'+link+'<p>The installed game downloads scenery from this PC on your home network. Keep this server awake and connected. Cached Offline mode remains available; the managed installation limit is 5 GB.</p><p>This is a trusted-LAN HTTP service. It does not provide internet hosting. The installer is unsigned; no verified publisher or SmartScreen reputation is claimed.</p><p>Install on Windows x64 with suitable graphics drivers. Connect your joystick and calibrate it on that PC. Quest Link is installed separately for VR.</p></body></html>')
        if u.path=='/health.json':return self.page(json.dumps({'service':'FlightlineLAN','manifest_sha256':c.manifest_sha,'chunks':len(c.chunks),'installer_ready':bool(c.installer())}),kind='application/json')
        if u.path=='/downloads/release.json':
            r=c.installer()
            if not r:return self.page('Installer not ready',503,'text/plain')
            return self.page(json.dumps({k:r[k] for k in ['filename','bytes','sha256','signature','installed_payload_bytes','cloud_origin','budget_bytes'] if k in r}),kind='application/json')
        route=c.resolve(u.path)
        if not route:return self.page('Not found',404,'text/plain')
        p,kind,etag,attachment,base=route
        try:
            p.resolve().relative_to(base)
            if any(parent.is_symlink() for parent in [p,*p.parents] if parent!=base and base in parent.parents):return self.page('Not found',404,'text/plain')
        except (ValueError,OSError):return self.page('Not found',404,'text/plain')
        if not self.server.transfers.acquire(blocking=False):return self.page('Server busy; retry shortly',503,'text/plain')
        try:
            with p.open('rb') as source:
                size=os.fstat(source.fileno()).st_size;start=0;end=size-1;partial=False
                ranges=self.headers.get('Range')
                if ranges and (not self.headers.get('If-Range') or self.headers['If-Range']=='"'+str(etag)+'"'):
                    match=re.fullmatch(r'bytes=(\d*)-(\d*)',ranges)
                    valid=bool(match and (match[1] or match[2]) and size)
                    if valid:
                        if match[1]:start=int(match[1]);end=min(size-1,int(match[2])) if match[2] else size-1
                        else:start=max(0,size-int(match[2]));valid=int(match[2])>0
                        valid=valid and start<size and start<=end
                    if not valid:
                        self.send_headers(416,0,kind);self.send_header('Content-Range','bytes */'+str(size));self.end_headers();return
                    partial=True
                count=end-start+1;self.send_headers(206 if partial else 200,count,kind,etag,True);self.send_header('Accept-Ranges','bytes')
                if partial:self.send_header('Content-Range',f'bytes {start}-{end}/{size}')
                if attachment:self.send_header('Content-Disposition','attachment; filename="Flightline-Setup.exe"')
                self.end_headers()
                if self.command=='HEAD':return
                source.seek(start)
                while count:
                    data=source.read(min(128*1024,count))
                    if not data:break
                    self.wfile.write(data);count-=len(data)
        finally:self.server.transfers.release()

def main():
    p=argparse.ArgumentParser();p.add_argument('--bind',default='192.168.1.5');p.add_argument('--port',type=int,default=8766);p.add_argument('--subnet',default='192.168.1.0/24');a=p.parse_args()
    address=ipaddress.ip_address(a.bind);subnet=ipaddress.ip_network(a.subnet)
    if not isinstance(address,ipaddress.IPv4Address) or not any(address in ipaddress.ip_network(n) for n in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')) or address not in subnet:raise ValueError('bind must be the intended private LAN IPv4 address')
    logs=ROOT/'Saved/LANServer';logs.mkdir(parents=True,exist_ok=True)
    logging.basicConfig(level=logging.INFO,handlers=[logging.handlers.RotatingFileHandler(logs/'server.log',maxBytes=4*1024*1024,backupCount=2)],format='%(asctime)s %(message)s')
    if os.name=='nt':
        import ctypes
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    content=Content(ROOT/'CloudSceneryHost',ROOT/'InstallerRelease-LAN')
    server=Server((a.bind,a.port),content,a.subnet);server.timeout=.5
    token=secrets.token_hex(16)
    status={'pid':os.getpid(),'token':token,'bind':a.bind,'port':a.port,'subnet':a.subnet,'url':f'http://{a.bind}:{a.port}/','manifest_sha256':content.manifest_sha,'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
    atomic_json(logs/'server-status.json',status);logging.info('Serving read-only LAN content at %s:%s',a.bind,a.port)
    try:
        while read_json(logs/'stop-request.json',{}).get('token')!=token:server.handle_request()
    finally:server.server_close();logging.info('LAN content server stopped')

if __name__=='__main__':main()
