from pathlib import Path
import gzip,hashlib,io,json,tempfile,unittest,zipfile
from unittest.mock import patch
import configure_clone as setup
import dev_workflow as workflow
from backup_source import STORAGE_ID,atomic_json,digest,read_json

class Response(io.BytesIO):
    def __init__(self,data,url):super().__init__(data);self.url=url;self.headers={'Content-Length':str(len(data))}

class CloneWorkflow(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.base=Path(self.tmp.name);self.root=self.base/'clone';self.root.mkdir();self.seed=self.base/'seed';self.seed.mkdir();self.store=self.base/'backups';self.store.mkdir()
        (self.root/'Flightline.uproject').write_text('{}');(self.root/'CREDITS.txt').write_text('credits');(self.root/'Source').mkdir();(self.root/'Source/main.cpp').write_text('v1')
        (self.root/'FdmRuntime').mkdir();(self.root/'FdmRuntime/backend.py').write_text('physics')
        atomic_json(self.store/'storage-id.json',{'id':STORAGE_ID})
        name='SceneryRuntime/Northeast/0_0.f32';payload=b'\x00'*4;buffer=io.BytesIO()
        with zipfile.ZipFile(buffer,'w') as z:z.writestr(name,payload)
        self.zip=buffer.getvalue();ident=hashlib.sha256(self.zip).hexdigest()
        m={'schema':1,'bootstrap':['SceneryRuntime/Northeast/index.json'],'files':{name:{'bytes':4,'sha256':hashlib.sha256(payload).hexdigest(),'chunk':ident}},'chunks':{ident:{'bytes':len(self.zip),'unpacked':4,'files':[name],'url':'chunks/'+ident+'.zip'}}}
        manifest=self.seed/'cloud-manifest.json.gz'
        with gzip.open(manifest,'wt') as f:json.dump(m,f)
        core=self.seed/'Flightline/SceneryRuntime/Northeast/index.json';core.parent.mkdir(parents=True);core.write_text('{}')
        catalog=self.seed/'Flightline/cloud-source-images.json';catalog.write_text('{"images":[]}')
        files={p.relative_to(self.seed).as_posix():{'bytes':p.stat().st_size,'sha256':digest(p)} for p in self.seed.rglob('*') if p.is_file()}
        receipt=self.seed/'runtime-seed.json';atomic_json(receipt,{'schema':1,'dataset_sha256':digest(manifest),'files':files,'bytes':sum(r['bytes'] for r in files.values())})
        assets=self.base/'assets';assets.mkdir()
        self.spec={'service_url':'http://192.168.1.5:8766/','manifest_sha256':digest(manifest),'seed_share':str(self.seed),'seed_receipt_sha256':digest(receipt),'backup_store':str(self.store),'bulk_assets':str(assets)}
        self.origin=patch('configure_clone.subprocess.check_output',return_value=setup.REPO+'\n');self.origin.start()
    def tearDown(self):self.origin.stop();self.tmp.cleanup()
    def opener(self):
        outer=self
        class Opener:
            def open(self,request,timeout=None):
                url=request if isinstance(request,str) else request.full_url
                data=json.dumps({'service':'FlightlineLAN','manifest_sha256':outer.spec['manifest_sha256']}).encode() if url.endswith('/health.json') else outer.zip
                return Response(data,url)
        return Opener()
    def provision(self):
        with patch('urllib.request.build_opener',return_value=self.opener()):return setup.provision(self.root,self.spec)
    def test_real_cache_and_bootstrap_integrity_in_isolated_fixture(self):
        result=self.provision();self.assertEqual(result['verified_chunks'],1)
        state=read_json(self.root/'DevRuntime/Flightline/.cloud/state.json');self.assertEqual(state['downloads'],1);self.assertEqual(state['errors'],0)
    def test_bad_seed_hash_and_unsafe_manifest_fail_without_overwriting_source(self):
        original=(self.root/'Source/main.cpp').read_bytes();bad=dict(self.spec,seed_receipt_sha256='0'*64)
        with self.assertRaises(ValueError):setup.provision(self.root,bad)
        receipt=self.seed/'runtime-seed.json';data=read_json(receipt);data['files']['../outside']={'bytes':1,'sha256':'a'*64};atomic_json(receipt,data)
        with self.assertRaises(ValueError):setup.provision(self.root,dict(self.spec,seed_receipt_sha256=digest(receipt)))
        self.assertEqual((self.root/'Source/main.cpp').read_bytes(),original)
    def test_existing_unowned_runtime_is_refused(self):
        runtime=self.root/'DevRuntime';runtime.mkdir();(runtime/'user.txt').write_text('keep')
        with self.assertRaises(ValueError):setup.provision(self.root,self.spec)
        self.assertEqual((runtime/'user.txt').read_text(),'keep')
    def test_clone_configuration_preserves_source_and_custom_settings(self):
        saved=self.root/'Saved/Controls/local.txt';saved.parent.mkdir(parents=True);saved.write_text('personal calibration')
        with patch('urllib.request.build_opener',return_value=self.opener()),patch('configure_clone.detect_engine',return_value=None),patch('gamepc_task.install') as task:
            result=setup.configure(self.root,self.spec);task.assert_called_once();self.assertTrue(result['project_file_restore_verified'])
        cfg=read_json(self.root/'DevRuntime/cloud-settings.json');cfg['enabled']=False;cfg['download_bytes_per_second']=1234567;atomic_json(self.root/'DevRuntime/cloud-settings.json',cfg)
        self.provision();self.assertEqual(read_json(self.root/'DevRuntime/cloud-settings.json'),cfg)
        self.assertEqual(saved.read_text(),'personal calibration');self.assertEqual((self.root/'Source/main.cpp').read_text(),'v1')
    def runtime(self):
        p=self.root/'DevRuntime';p.mkdir(exist_ok=True);atomic_json(p/'.flightline-dev-runtime.json',{'owner':setup.OWNER});return p
    def test_payload_deployment_preserves_saves_cache_and_settings(self):
        runtime=self.runtime();name='Flightline/Binaries/Win64/Flightline.exe';target=runtime/name;target.parent.mkdir(parents=True);target.write_bytes(b'old')
        for n in ['Flightline/Saved/local.txt','Flightline/.cloud/ledger.json','Flightline/SceneryRuntime/height.f32','cloud-settings.json']:
            p=runtime/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'keep')
        source=self.base/'new.exe';source.write_bytes(b'new');old={name:{'sha256':digest(target),'bytes':3}}
        records=workflow.deploy(runtime,{name:source},old,self.base/'rollback');self.assertEqual(records[name]['sha256'],digest(source));self.assertEqual((self.base/'rollback/files'/name).read_bytes(),b'old')
        self.assertEqual((runtime/'Flightline/Saved/local.txt').read_bytes(),b'keep')
        with self.assertRaises(ValueError):workflow.deploy(runtime,{'../escape':source},{},self.base/'bad')
    def test_failed_second_payload_rolls_back_first(self):
        runtime=self.runtime();names=['Flightline/Binaries/Win64/Flightline.exe','Engine/test.dll'];sources={};old={}
        for i,name in enumerate(names):
            p=runtime/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'old');s=self.base/('new'+str(i));s.write_bytes(b'new');sources[name]=s;old[name]={'bytes':3,'sha256':digest(p)}
        real=workflow.os.replace
        def fail(src,dest):
            if str(src).endswith('.dev-stage') and Path(dest)==runtime/names[1]:raise PermissionError('injected locked file')
            return real(src,dest)
        with patch('dev_workflow.os.replace',side_effect=fail),self.assertRaises(PermissionError):workflow.deploy(runtime,sources,old,self.base/'rollback')
        self.assertTrue(all((runtime/n).read_bytes()==b'old' for n in names))
    def test_initial_cook_code_only_update_and_asset_recook_with_fake_toolchain(self):
        runtime=self.runtime();engine=self.base/'engine';batch=engine/'Engine/Build/BatchFiles';batch.mkdir(parents=True);(batch/'Build.bat').write_text('fixture');atomic_json(engine/'Engine/Build/Build.version',{'MajorVersion':5,'MinorVersion':8,'PatchVersion':3})
        atomic_json(self.root/'dev-settings.json',{'runtime':str(runtime),'engine_root':str(engine)})
        kinds=[]
        def fake(root,e,args,log):
            if len(args)>1 and args[1]=='FlightlineEditor':return
            cooked=Path(args[0]).name=='RunUAT.bat';kinds.append(cooked)
            out=Path(next(x.split('=',1)[1] for x in args if str(x).startswith('-archivedirectory=')))/'Windows/Flightline/Binaries/Win64/Flightline.exe' if cooked else root/'Binaries/Win64/Flightline.exe'
            out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(b'compiled-'+(root/'Source/main.cpp').read_bytes())
        with patch('dev_workflow.run_build',side_effect=fake):
            self.assertEqual(workflow.build(self.root)['kind'],'fresh-cook');(self.root/'Source/main.cpp').write_text('v2');self.assertEqual(workflow.build(self.root)['kind'],'code-only')
            content=self.root/'Content';content.mkdir();(content/'changed.uasset').write_bytes(b'changed');self.assertEqual(workflow.build(self.root)['kind'],'fresh-cook')
        self.assertEqual(kinds,[True,False,True])
    def test_clone_bootstrap_refuses_dirty_or_unrelated_folders(self):
        import clone_on_gamepc
        (self.root/'.git').mkdir()
        with patch('clone_on_gamepc.find_git',return_value='git'),patch('clone_on_gamepc.subprocess.check_output',side_effect=[(clone_on_gamepc.URL+'\n').encode(),b' M Source/main.cpp']),patch('clone_on_gamepc.subprocess.run') as run:
            # Text origin is what check_output(text=True) returns.
            with patch('clone_on_gamepc.subprocess.check_output',side_effect=[clone_on_gamepc.URL+'\n',b' M Source/main.cpp']),self.assertRaises(ValueError):clone_on_gamepc.clone(self.root)
            run.assert_not_called()
        with patch('clone_on_gamepc.find_git',return_value='git'),patch('clone_on_gamepc.subprocess.check_output',return_value='https://github.com/other/project.git\n'),self.assertRaises(ValueError):clone_on_gamepc.clone(self.root)

if __name__=='__main__':unittest.main(verbosity=2)
