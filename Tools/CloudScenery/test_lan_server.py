"""LAN delivery fixtures use only loopback and isolated temporary files."""
from pathlib import Path
import gzip,hashlib,http.client,json,tempfile,threading,unittest,zipfile
from lan_server import Content,Server
from cache_service import digest,is_lan_origin,Cache,settings_for_mode

class LanDelivery(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);self.host=self.root/'host';self.release=self.root/'release';(self.host/'chunks').mkdir(parents=True);self.release.mkdir()
        name='SceneryRuntime/Northeast/1_1.f32';data=b'scenery fixture'*100
        archive=self.host/'sample.zip'
        with zipfile.ZipFile(archive,'w') as z:z.writestr(name,data)
        self.ident=digest(archive);archive.rename(self.host/'chunks'/(self.ident+'.zip'))
        m={'schema':1,'bootstrap':[],'files':{name:{'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'chunk':self.ident}},'chunks':{self.ident:{'bytes':(self.host/'chunks'/(self.ident+'.zip')).stat().st_size,'unpacked':len(data),'url':'chunks/'+self.ident+'.zip','files':[name]}}}
        with gzip.open(self.host/'cloud-manifest.json.gz','wt') as f:json.dump(m,f)
        self.exe=b'MZ installer fixture';(self.release/'Flightline-Setup.exe').write_bytes(self.exe);self.exe_sha=hashlib.sha256(self.exe).hexdigest();(self.release/'Flightline-Setup.exe.sha256').write_text(self.exe_sha)
        (self.release/'installer-release.json').write_text(json.dumps({'sha256':self.exe_sha,'bytes':len(self.exe),'filename':'Flightline-Setup.exe','signature':'UNSIGNED','cloud_origin':'http://192.168.1.5:8766/','installed_payload_bytes':1000,'budget_bytes':5_000_000_000,'test_directory':'private-path-not-for-serving'}))
        self.content=Content(self.host,self.release);self.server=Server(('127.0.0.1',0),self.content,'127.0.0.0/8');self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
    def tearDown(self):self.server.shutdown();self.server.server_close();self.thread.join();self.temp.cleanup()
    def request(self,path,method='GET',headers=None):
        c=http.client.HTTPConnection('127.0.0.1',self.server.server_port,timeout=5);c.request(method,path,headers=headers or {});r=c.getresponse();result=(r.status,dict(r.getheaders()),r.read());c.close();return result
    def test_index_and_public_metadata_exclude_private_paths(self):
        self.assertIn(b'Download Flightline',self.request('/')[2]);self.assertNotIn(b'private-path-not-for-serving',self.request('/downloads/release.json')[2])
    def test_installer_ranges_and_head(self):
        path='/downloads/'+self.exe_sha+'/Flightline-Setup.exe'
        code,h,b=self.request(path,headers={'Range':'bytes=2-6'});self.assertEqual((code,b),(206,self.exe[2:7]));self.assertIn('Content-Disposition',h)
        code,h,b=self.request(path,'HEAD');self.assertEqual(code,200);self.assertEqual(int(h['Content-Length']),len(self.exe));self.assertEqual(b,b'')
        self.assertEqual(self.request(path,headers={'Range':'bytes=999999-'})[0],416)
        self.assertEqual(self.request(path,headers={'Range':'bytes=-3'})[2],self.exe[-3:])
    def test_unknown_traversal_host_and_write_rejected(self):
        for p in ['/Saved/AWSSetup/config','/scenery/not-a-manifest','/../credentials','/%2e%2e/credentials']:
            self.assertIn(self.request(p)[0],[400,404])
        self.assertEqual(self.request('/','POST')[0],405)
        self.assertEqual(self.request('/',headers={'Host':'unrelated.example'})[0],400)
    def test_real_manifest_and_chunk_bytes(self):
        prefix='/scenery/'+self.content.manifest_sha+'/'
        self.assertEqual(hashlib.sha256(self.request(prefix+'cloud-manifest.json.gz')[2]).hexdigest(),self.content.manifest_sha)
        self.assertEqual(hashlib.sha256(self.request(prefix+'chunks/'+self.ident+'.zip')[2]).hexdigest(),self.ident)
    def test_http_is_explicit_and_only_rfc1918(self):
        for origin in ['http://192.168.1.5:8766/','http://10.0.0.2/','http://172.16.0.1/']:self.assertTrue(is_lan_origin(origin))
        for origin in ['http://8.8.8.8/','http://example.com/','http://127.0.0.1/','http://169.254.1.2/','http://192.168.1.5@evil.example/','http://192.168.1.5/?key=x','http://192.168.1.5:0/']:self.assertFalse(is_lan_origin(origin))
        m={'schema':1,'files':{},'chunks':{},'bootstrap':[]}
        with self.assertRaises(ValueError):Cache(self.root/'denied',m,'http://192.168.1.5:8766/',True,reserve=0)
        c=Cache(self.root/'allowed',m,'http://192.168.1.5:8766/',True,reserve=0,allow_lan_http=True);self.assertTrue(c.lan_http)
        with self.assertRaises(ValueError):Cache(self.root/'public-denied',m,'http://8.8.8.8/',True,reserve=0,allow_lan_http=True)
    def test_lan_default_requires_explicit_cloud_choice(self):
        base={'origin':'','enabled':False,'manifest_sha256':'a'*64};default={'schema':1,'enabled':True,'origin':'http://192.168.1.5:8766/','manifest_sha256':'a'*64,'allow_lan_http':True}
        self.assertEqual(settings_for_mode(base,default,'offline'),base)
        self.assertTrue(settings_for_mode(base,default,'cloud')['allow_lan_http'])
        default['allow_lan_http']=False;self.assertEqual(settings_for_mode(base,default,'cloud'),base)

if __name__=='__main__':unittest.main(verbosity=2)
