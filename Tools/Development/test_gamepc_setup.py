from pathlib import Path
import base64,json,sys,tempfile,unittest
from unittest.mock import patch
from backup_source import STORAGE_ID,atomic_json,digest
import setup_gamepc,gamepc_task

class GamePCSetup(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.seed=self.root/'seed';self.store=self.root/'store';self.dest=self.root/'workspace'
        (self.seed/'Source').mkdir(parents=True);self.store.mkdir();(self.seed/'Flightline.uproject').write_text('{}');(self.seed/'Source/main.cpp').write_text('code')
        records={p.relative_to(self.seed).as_posix():{'bytes':p.stat().st_size,'sha256':digest(p)} for p in self.seed.rglob('*') if p.is_file()}
        atomic_json(self.seed/'authoring-manifest.json',{'schema':1,'files':records,'bytes':sum(r['bytes'] for r in records.values()),'bulk_assets':r'\\192.168.1.5\FlightlineAssets'})
        atomic_json(self.store/'storage-id.json',{'id':STORAGE_ID})
    def tearDown(self):self.tmp.cleanup()
    def args(self,*extra):return ['setup_gamepc.py','--source',str(self.seed),'--workspace',str(self.dest),'--store',str(self.store),'--client','TestGamePC',*extra]
    def test_seed_copy_backup_restore_and_mocked_task_then_resume_preserves_edits(self):
        with patch.object(sys,'argv',self.args()),patch('socket.gethostname',return_value='gamePC'),patch('gamepc_task.install') as task:setup_gamepc.main();task.assert_called_once()
        proof=json.loads((self.dest/'Saved/DevelopmentStorage/setup-proof.json').read_text());self.assertTrue(proof['remote_project_file_restore_verified']);self.assertTrue(proof['scheduled_task_installed'])
        (self.dest/'Source/main.cpp').write_text('new user edit')
        with patch.object(sys,'argv',self.args('--resume')),patch('socket.gethostname',return_value='gamePC'),patch('gamepc_task.install'):setup_gamepc.main()
        self.assertEqual((self.dest/'Source/main.cpp').read_text(),'new user edit')
    def test_nonempty_unmanaged_workspace_is_never_overwritten(self):
        self.dest.mkdir();(self.dest/'keep.txt').write_text('keep')
        with patch.object(sys,'argv',self.args()),patch('socket.gethostname',return_value='gamePC'),self.assertRaises(ValueError):setup_gamepc.main()
        self.assertEqual((self.dest/'keep.txt').read_text(),'keep')
    def test_task_is_limited_interactive_and_does_not_embed_credentials(self):
        python=self.root/'FdmRuntime/python/pythonw.exe';python.parent.mkdir(parents=True);python.write_bytes(b'fixture-not-executed')
        with patch('gamepc_task.subprocess.run') as run:gamepc_task.install(self.root)
        args=run.call_args.args[0];script=base64.b64decode(args[-1]).decode('utf-16le')
        self.assertIn('-LogonType Interactive -RunLevel Limited',script);self.assertIn('-Minutes 5',script);self.assertNotIn('-Password',script);self.assertNotIn('-RunLevel Highest',script)

if __name__=='__main__':unittest.main(verbosity=2)
