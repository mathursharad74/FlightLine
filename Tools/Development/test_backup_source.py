from pathlib import Path
import json, tempfile, unittest
from unittest.mock import patch
from backup_source import STORAGE_ID, atomic_json, digest, inventory, Lock, restore, selected_files, snapshot

class Backups(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.work=self.root/'work';self.store=self.root/'store'
        (self.work/'Source').mkdir(parents=True);self.store.mkdir()
        (self.work/'Flightline.uproject').write_text('{}');(self.work/'Source/main.cpp').write_text('version one')
        atomic_json(self.store/'storage-id.json',{'id':STORAGE_ID})
    def tearDown(self):self.tmp.cleanup()
    def backup(self):return snapshot(self.work,self.store,'gamePC',reserve=0,quota=10000000)
    def test_versions_dedup_deletion_and_full_restore(self):
        one=self.backup();two=self.backup();self.assertEqual(two['new_object_bytes'],0)
        (self.work/'Source/main.cpp').write_text('version two');three=self.backup()
        (self.work/'Source/main.cpp').unlink();four=self.backup()
        for proof,text in [(one,'version one'),(three,'version two')]:
            dest=self.root/('restore-'+text);restore(self.store,proof['snapshot'],dest);self.assertEqual((dest/'Source/main.cpp').read_text(),text)
        dest=self.root/'restore-deletion';restore(self.store,four['snapshot'],dest);self.assertFalse((dest/'Source/main.cpp').exists())
    def test_personal_build_credentials_and_bulk_data_excluded(self):
        for name in ['Saved/Controls/private.txt','.aws/credentials','Binaries/game.exe','SourceAssets/Northeast/huge.bin','Tools/AWSCLI/private.txt']:
            p=self.work/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('excluded')
        self.assertEqual(set(inventory(self.work)[0]),{'Flightline.uproject','Source/main.cpp'})
    def test_failed_copy_does_not_publish_new_version(self):
        one=self.backup();(self.work/'Source/main.cpp').write_text('changed')
        with patch('backup_source.checked_copy',side_effect=OSError('network disconnected')),self.assertRaises(OSError):self.backup()
        self.assertEqual(len(list((self.store/'clients/gamePC/snapshots').glob('*.json'))),1)
        self.assertTrue(Path(one['snapshot']).exists())
    def test_corrupt_object_rejects_restore_and_new_snapshot(self):
        one=self.backup();data=json.loads(Path(one['snapshot']).read_text());sha=data['files']['Source/main.cpp']['sha256'];p=self.store/'objects'/sha[:2]/sha;p.write_text('corrupt')
        with self.assertRaises(ValueError):restore(self.store,one['snapshot'],self.root/'bad')
        with self.assertRaises(ValueError):self.backup()
    def test_restore_rejects_traversal_and_nonempty_destination(self):
        one=self.backup();p=Path(one['snapshot']);data=json.loads(p.read_text());data['files']['../escape']=data['files'].pop('Source/main.cpp');atomic_json(p,data)
        with self.assertRaises(ValueError):restore(self.store,p,self.root/'dest')
        with self.assertRaises(ValueError):restore(self.store,p,self.work)
    def test_free_space_and_quota_are_enforced(self):
        with self.assertRaises(OSError):snapshot(self.work,self.store,'gamePC',reserve=10**20)
        with self.assertRaises(OSError):snapshot(self.work,self.store,'gamePC',reserve=0,quota=1)
    def test_lock_rejects_concurrent_writer(self):
        with Lock(self.store/'backup.lock'),self.assertRaises(RuntimeError):self.backup()
    def test_changed_source_cannot_publish_snapshot(self):
        with patch('backup_source.verify_stable',side_effect=RuntimeError('source changed')),self.assertRaises(RuntimeError):self.backup()
        self.assertFalse((self.store/'clients/gamePC/snapshots').exists())
    def test_store_must_be_initialized_and_separate(self):
        with self.assertRaises(FileNotFoundError):snapshot(self.work,self.root/'unknown','gamePC',reserve=0)
        with self.assertRaises(ValueError):snapshot(self.work,self.store,'../bad',reserve=0)
    def test_authoring_symlink_rejected(self):
        try:(self.work/'Source/link.cpp').symlink_to(self.work/'Source/main.cpp')
        except OSError:self.skipTest('symlink privilege unavailable')
        with self.assertRaises(ValueError):self.backup()
    def test_windows_junction_rejected(self):
        import os,subprocess
        if os.name!='nt':self.skipTest('Windows junction test')
        target=self.root/'external';target.mkdir();link=self.work/'Source/junction'
        result=subprocess.run(['cmd.exe','/c','mklink','/J',str(link),str(target)],capture_output=True)
        if result.returncode:self.skipTest('junction creation unavailable')
        try:
            with self.assertRaises(ValueError):self.backup()
        finally:
            if link.exists():link.rmdir()

if __name__=='__main__':unittest.main(verbosity=2)
