"""Cache/transport fault tests with explicitly enabled loopback-only HTTP fixtures."""
from pathlib import Path
import unittest,tempfile,threading,http.server,functools,os,json,zipfile,time,copy
from unittest.mock import patch
from cache_service import Cache,digest,validate_manifest,atomic_json,LIMIT,InstallLock

class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_GET(self):
        self.server.requests+=1
        if self.server.corrupt:
            self.send_response(200);self.send_header('Content-Length','12');self.end_headers();self.wfile.write(b'bad download');return
        if self.server.delay:time.sleep(self.server.delay)
        super().do_GET()

class CacheTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='flightline-cloud-');self.base=Path(self.tmp.name);self.host=self.base/'host';(self.host/'chunks').mkdir(parents=True);self.root=self.base/'install';self.root.mkdir()
        self.m={'schema':1,'files':{},'chunks':{},'bootstrap':[]};self.ids=[]
        for i in range(3):
            name=f'SceneryRuntime/Northeast/{i}_0.f32';data=os.urandom(180000);f=self.host/'source';f.write_bytes(data);z=self.host/'temp.zip'
            with zipfile.ZipFile(z,'w',zipfile.ZIP_STORED) as archive:archive.writestr(name,data)
            ident=digest(z);z.rename(self.host/'chunks'/(ident+'.zip'));self.ids.append(ident);self.m['files'][name]={'bytes':len(data),'sha256':digest(f),'chunk':ident};self.m['chunks'][ident]={'bytes':(self.host/'chunks'/(ident+'.zip')).stat().st_size,'unpacked':len(data),'files':[name],'url':'chunks/'+ident+'.zip'}
        self.http=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(self.host)));self.http.requests=0;self.http.corrupt=False;self.http.delay=0
        self.thread=threading.Thread(target=self.http.serve_forever,daemon=True);self.thread.start();self.origin=f'http://127.0.0.1:{self.http.server_port}'
    def tearDown(self):self.http.shutdown();self.http.server_close();self.thread.join();self.tmp.cleanup()
    def cache(self,**kwargs):return Cache(self.root,self.m,self.origin,enabled=True,allow_test_http=True,budget=kwargs.pop('budget',800000),rate=10_000_000,reserve=8192,**kwargs)
    def test_offline_never_opens_network(self):
        c=Cache(self.root,self.m,enabled=False,budget=800000,reserve=8192)
        with patch('urllib.request.build_opener',side_effect=AssertionError('offline network')):self.assertFalse(c.fetch(self.ids[0]));c.tick()
        self.assertEqual(self.http.requests,0)
    def test_expected_download_cancellation_on_shutdown_is_not_transport_failure(self):
        c=self.cache();name=self.m['chunks'][self.ids[0]]['files'][0]
        def cancel(_):c.stop.set();raise InterruptedError('stopped')
        with patch.object(c,'read_demands',side_effect=lambda:setattr(c,'demands',[name])),patch.object(c,'fetch',side_effect=cancel):c.tick()
        self.assertEqual(c.errors,0);self.assertEqual(c.message,'stopped')
    def test_unexpected_interruption_is_still_reported(self):
        c=self.cache();name=self.m['chunks'][self.ids[0]]['files'][0]
        with patch.object(c,'read_demands',side_effect=lambda:setattr(c,'demands',[name])),patch.object(c,'fetch',side_effect=InterruptedError('unexpected')):c.tick()
        self.assertEqual(c.errors,1);self.assertIn(self.ids[0],c.retry)
    def test_production_requires_explicit_https_origin(self):
        with self.assertRaises(ValueError):Cache(self.root,self.m,self.origin,enabled=True)
        with self.assertRaises(ValueError):Cache(self.root,self.m,'',enabled=True)
    def test_cold_then_warm_cache(self):
        c=self.cache();self.assertTrue(c.fetch(self.ids[0]));n=self.http.requests
        c2=self.cache();self.assertTrue(c2.fetch(self.ids[0]));self.assertEqual(self.http.requests,n);self.assertEqual(len(c2.cached),1)
        name=self.m['chunks'][self.ids[0]]['files'][0];self.assertEqual(digest(c2.path(name)),self.m['files'][name]['sha256'])
    def test_lru_eviction_counts_transaction_peak(self):
        c=self.cache(budget=450000);self.assertTrue(c.fetch(self.ids[0]));stop=threading.Event()
        def acknowledge():
            while not stop.wait(.01):
                from cache_service import read_json
                s=read_json(c.control/'state.json',{});atomic_json(c.control/'demands.json',{'updated':time.time(),'seen_generation':s.get('generation',0),'requests':[],'leases':[]})
        t=threading.Thread(target=acknowledge);t.start()
        try:self.assertTrue(c.fetch(self.ids[1]))
        finally:stop.set();t.join()
        self.assertNotIn(self.ids[0],c.cached);self.assertLessEqual(sum(p.stat().st_size for p in self.root.rglob('*') if p.is_file()),c.budget)
    def test_no_consumer_acknowledgement_prevents_eviction(self):
        c=self.cache(budget=450000);c.fetch(self.ids[0]);self.assertFalse(c.fetch(self.ids[1]));self.assertIn(self.ids[0],c.cached)
    def test_late_read_lease_cancels_retirement_after_ack(self):
        c=self.cache(budget=450000);c.fetch(self.ids[0]);name=self.m['chunks'][self.ids[0]]['files'][0];stop=threading.Event()
        def late_reader():
            from cache_service import read_json
            while not stop.wait(.01):
                s=read_json(c.control/'state.json',{});g=s.get('generation',0)
                atomic_json(c.control/'demands.json',{'updated':time.time(),'seen_generation':g,'requests':[],'leases':[name] if g>=2 else []})
        t=threading.Thread(target=late_reader);t.start()
        try:self.assertFalse(c.fetch(self.ids[1]))
        finally:stop.set();t.join()
        self.assertIn(name,c.ready);self.assertTrue(c.path(name).exists())
    def test_failed_multi_file_publication_rolls_back(self):
        c=self.cache();real=os.replace
        def failure(src,dest):
            if str(dest).endswith('.f32'):raise OSError('injected publish failure')
            return real(src,dest)
        with patch('cache_service.os.replace',side_effect=failure):
            with self.assertRaises(OSError):c.fetch(self.ids[0])
        self.assertFalse(c.cached);self.assertFalse(list((self.root/'SceneryRuntime').rglob('*.f32')) if (self.root/'SceneryRuntime').exists() else [])
    def test_bootstrap_cannot_overlap_evictable_files(self):
        m=copy.deepcopy(self.m);m['bootstrap']=[next(iter(m['files']))]
        with self.assertRaises(ValueError):validate_manifest(m)
    def test_read_lease_prevents_eviction(self):
        c=self.cache(budget=450000);c.fetch(self.ids[0]);name=self.m['chunks'][self.ids[0]]['files'][0];c.pins={name};n=self.http.requests
        self.assertFalse(c.fetch(self.ids[1]));self.assertIn(name,c.ready);self.assertEqual(self.http.requests,n)
    def test_budget_includes_core(self):
        (self.root/'core.bin').write_bytes(b'x'*300000)
        c=self.cache(budget=450000);self.assertFalse(c.fetch(self.ids[0]));self.assertEqual(self.http.requests,0)
    def test_oversized_core_refuses_launch(self):
        (self.root/'core.bin').write_bytes(b'x'*300000)
        with self.assertRaises(ValueError):self.cache(budget=200000)
    def test_corrupt_http_response_never_published(self):
        c=self.cache();self.http.corrupt=True
        with self.assertRaises(ValueError):c.fetch(self.ids[0])
        self.assertEqual(c.downloads,0);self.assertFalse(c.cached);self.assertFalse(list(c.control.glob('*.part')))
    def test_tampered_cached_file_rejected_on_restart(self):
        c=self.cache();c.fetch(self.ids[0]);name=self.m['chunks'][self.ids[0]]['files'][0];c.path(name).write_bytes(b'x'*self.m['files'][name]['bytes']);c2=self.cache();self.assertNotIn(name,c2.ready)
    def test_manifest_traversal_rejected(self):
        m=copy.deepcopy(self.m);v=m['files'].pop(next(iter(m['files'])));m['files']['SceneryRuntime/../../outside']=v
        with self.assertRaises(ValueError):validate_manifest(m)
    def test_manifest_membership_and_sizes_rejected(self):
        for change in ['membership','size','url']:
            m=copy.deepcopy(self.m);c=m['chunks'][self.ids[0]]
            if change=='membership':c['files']=['SceneryRuntime/missing']
            elif change=='size':c['unpacked']+=1
            else:c['url']='https://different.invalid/data'
            with self.assertRaises(ValueError):validate_manifest(m)
    def test_stale_request_does_not_download(self):
        c=self.cache();atomic_json(c.control/'demands.json',{'updated':time.time()-100,'requests':list(self.m['files']),'leases':[]});c.tick();self.assertEqual(self.http.requests,0)
    def test_unknown_optional_file_is_acknowledged_absent(self):
        c=self.cache();atomic_json(c.control/'demands.json',{'updated':time.time(),'requests':['SceneryRuntime/optional.png'],'leases':[]});c.tick();self.assertIn('SceneryRuntime/optional.png',c.absent);self.assertEqual(self.http.requests,0)
    def test_real_demand_completes_asynchronously(self):
        c=self.cache();name=self.m['chunks'][self.ids[0]]['files'][0];atomic_json(c.control/'demands.json',{'updated':time.time(),'requests':[name],'leases':[name]});self.http.delay=.3
        worker=threading.Thread(target=c.tick);start=time.monotonic();worker.start();self.assertFalse(c.path(name).exists());self.assertLess(time.monotonic()-start,.2);worker.join(5);self.assertIn(name,c.ready)
    def test_recovery_cleans_partial_and_uncommitted_transaction(self):
        c=self.cache();name=self.m['chunks'][self.ids[0]]['files'][0];dest=c.path(name);dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b'partial');(c.control/'old.part').write_bytes(b'bad');atomic_json(c.control/'transaction.json',{'chunk':self.ids[0]});c2=self.cache();self.assertFalse(dest.exists());self.assertFalse(list(c2.control.glob('*.part')))
    def test_total_limit_cannot_be_raised_by_config(self):
        c=Cache(self.root,self.m,enabled=False,budget=9_000_000_000,reserve=0);self.assertEqual(c.budget,LIMIT)
    def test_only_one_cache_service_per_installation(self):
        p=self.root/'.cloud/launch.lock'
        with InstallLock(p):
            with self.assertRaises(ValueError):
                with InstallLock(p):pass
        with InstallLock(p):pass
    def test_whole_install_budget_includes_external_core(self):
        c=Cache(self.root,self.m,enabled=False,budget=LIMIT,external_bytes=123456789,reserve=0)
        self.assertEqual(c.budget,LIMIT-123456789)
        from cache_service import read_json
        s=read_json(c.control/'state.json')
        self.assertEqual(s['budget_bytes'],LIMIT)
        self.assertGreaterEqual(s['managed_bytes'],123456789)
    def test_same_origin_redirect_only(self):
        from cache_service import SameOriginRedirect
        import urllib.request
        handler=SameOriginRedirect('https://example.invalid/scenery/')
        req=urllib.request.Request('https://example.invalid/scenery/a')
        with self.assertRaises(ValueError):handler.redirect_request(req,None,302,'redirect',{},'https://other.invalid/a')
        self.assertEqual(handler.redirect_request(req,None,302,'redirect',{},'https://example.invalid/scenery/b').full_url,'https://example.invalid/scenery/b')
    def test_current_process_is_alive(self):
        from cache_service import process_alive
        self.assertTrue(process_alive(os.getpid()));self.assertFalse(process_alive(-1))
    def test_exited_process_is_not_running(self):
        from cache_service import process_alive
        import subprocess,sys
        child=subprocess.Popen([sys.executable,'-c','pass']);child.wait()
        self.assertFalse(process_alive(child.pid))
    def test_metadata_record_capacity_protects_active_data(self):
        with patch('cache_service.MAX_READY_FILES',1):
            c=self.cache();c.fetch(self.ids[0]);name=self.m['chunks'][self.ids[0]]['files'][0];c.pins.add(name)
            self.assertFalse(c.fetch(self.ids[1]));self.assertEqual(len(c.ready),1);self.assertEqual(self.http.requests,1)
    def test_metadata_byte_capacity_protects_active_data(self):
        from cache_service import path_cost
        size=path_cost(self.m['chunks'][self.ids[0]]['files'])
        with patch('cache_service.MAX_READY_JSON',size+5):
            c=self.cache();c.fetch(self.ids[0]);c.pins.update(c.ready)
            self.assertFalse(c.fetch(self.ids[1]));self.assertEqual(c.ready_bytes,path_cost(c.ready))
    def test_restart_enforces_metadata_capacity(self):
        from cache_service import path_cost
        c=self.cache();c.fetch(self.ids[0]);c.fetch(self.ids[1])
        with patch('cache_service.MAX_READY_FILES',1):
            recovered=self.cache();self.assertEqual(len(recovered.ready),1);self.assertEqual(recovered.ready_bytes,path_cost(recovered.ready));self.assertEqual(len(recovered.cached),1)
    def test_control_publication_retries_windows_reader_sharing(self):
        real=os.replace;attempts=[]
        def sharing(src,dst):
            attempts.append(dst)
            if len(attempts)<4:raise PermissionError('injected Windows reader sharing')
            return real(src,dst)
        with patch('cache_service.os.replace',side_effect=sharing):atomic_json(self.root/'control.json',{'ready':True})
        self.assertEqual(len(attempts),4);self.assertTrue(json.loads((self.root/'control.json').read_text())['ready'])
    def test_persistent_control_permission_error_is_not_hidden(self):
        with patch('cache_service.os.replace',side_effect=PermissionError('denied')),patch('cache_service.time.sleep'),self.assertRaises(PermissionError):atomic_json(self.root/'denied.json',{})
    def test_background_cache_failure_propagates_to_launcher(self):
        import gzip,types
        from cache_service import _launch_locked
        path=self.root.parent/'launch-manifest.json.gz'
        with gzip.open(path,'wt') as f:json.dump(self.m,f)
        config=self.root.parent/'launch-config.json';atomic_json(config,{'manifest':path.name,'manifest_sha256':digest(path),'enabled':False})
        with patch('cache_service.Cache.run',side_effect=RuntimeError('controller fixture failure')),patch('cache_service.subprocess.run',return_value=types.SimpleNamespace(returncode=0)),self.assertRaisesRegex(RuntimeError,'controller fixture failure'):_launch_locked(config)
    def test_preparation_upgrade_cloud_uses_pinned_default_without_rewriting_preferences(self):
        from cache_service import settings_for_mode
        old={'origin':'','enabled':False,'manifest_sha256':'a'*64,'budget_bytes':12345,'download_bytes_per_second':77777}
        default={'schema':1,'origin':'https://example.invalid/scenery/','enabled':True,'manifest_sha256':'a'*64}
        resolved=settings_for_mode(old,default,'cloud');self.assertTrue(resolved['enabled']);self.assertEqual(resolved['origin'],default['origin']);self.assertEqual(resolved['budget_bytes'],12345);self.assertEqual(resolved['download_bytes_per_second'],77777);self.assertEqual(old['origin'],'')
    def test_offline_never_activates_bundled_host(self):
        from cache_service import settings_for_mode
        old={'origin':'','enabled':False,'manifest_sha256':'a'*64};default={'schema':1,'origin':'https://example.invalid/','enabled':True,'manifest_sha256':'a'*64}
        self.assertEqual(settings_for_mode(old,default,'offline'),old)
    def test_existing_disabled_custom_origin_is_preserved(self):
        from cache_service import settings_for_mode
        old={'origin':'https://old.invalid/','enabled':False,'manifest_sha256':'a'*64};default={'schema':1,'origin':'https://new.invalid/','enabled':True,'manifest_sha256':'a'*64}
        self.assertEqual(settings_for_mode(old,default,'cloud'),old)
    def test_mismatched_host_dataset_default_is_ignored(self):
        from cache_service import settings_for_mode
        old={'origin':'','enabled':False,'manifest_sha256':'a'*64};default={'schema':1,'origin':'https://example.invalid/','enabled':True,'manifest_sha256':'b'*64}
        self.assertEqual(settings_for_mode(old,default,'cloud'),old)

if __name__=='__main__':unittest.main(verbosity=2)
