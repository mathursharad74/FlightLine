"""Mocked AWS publication contracts; no AWS calls, costs or game changes."""
from pathlib import Path
import argparse,hashlib,io,json,tempfile,unittest
from unittest.mock import patch
import aws_host as host

class InstallerHosting(unittest.TestCase):
    def test_publication_filters_private_metadata_and_verifies_full_download(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);release=root/'InstallerRelease';setup=root/'Saved/AWSSetup';release.mkdir();setup.mkdir(parents=True)
            settings=root/'WindowsBuild-Cloud/cloud-settings.json';settings.parent.mkdir();manifest='1'*64
            settings.write_text(json.dumps({'manifest_sha256':manifest,'enabled':False,'origin':'','budget_bytes':5_000_000_000}))
            data=b'MZ installer fixture';sha=hashlib.sha256(data).hexdigest();(release/'Flightline-Setup.exe').write_bytes(data);(release/'Flightline-Setup.exe.sha256').write_text(sha)
            origin='https://fixture.cloudfront.net/scenery/'+manifest+'/'
            record={'filename':'Flightline-Setup.exe','bytes':len(data),'sha256':sha,'signature':'UNSIGNED','installed_payload_bytes':1000,'native_binary_sha256':'2'*64,'cloud_origin_configured':True,'cloud_origin':origin,'cloud_enabled':True,'budget_bytes':5_000_000_000,'test_directory':'private/local/path','validation':{'installed_solver_ready':True}}
            (release/'installer-release.json').write_text(json.dumps(record))
            record['validation'].update({name:True for name in ['full_installed_hash_check','upgrade_preserves_saved_and_settings','cache_controller_clean_exit','uninstall_removed_runtime_preserved_saved','installed_cloud_upgrade_origin_resolved']})
            (release/'installer-release.json').write_text(json.dumps(record))
            options=argparse.Namespace(action='upload-installer',apply=True)
            with patch.object(host,'ROOT',root),patch.object(host,'SETUP',setup),patch.object(host,'outputs',return_value={'BaseUrl':'https://fixture.cloudfront.net','BucketName':'fixture-private'}),patch.object(host,'cli') as cli:
                host.installer_action(options)
                self.assertEqual(cli.call_count,4)
                exe_args=cli.call_args_list[0].args[0];self.assertIn('--content-disposition',exe_args);self.assertIn('attachment; filename="Flightline-Setup.exe"',exe_args)
                public=json.loads((setup/'public-installer-release.json').read_text());self.assertNotIn('test_directory',public)
                self.assertEqual(json.loads(settings.read_text())['enabled'],False)
                receipt=json.loads((setup/'installer-upload-receipt.json').read_text())
                options.action='verify-installer';reply=io.BytesIO(data);reply.url=receipt['url']
                with patch.object(host.urllib.request,'urlopen',return_value=reply):host.installer_action(options)
                proof=json.loads((setup/'installer-endpoint-verification.json').read_text());self.assertEqual(proof['sha256'],sha)
                bad=io.BytesIO(b'corrupt');bad.url=receipt['url']
                with patch.object(host.urllib.request,'urlopen',return_value=bad),self.assertRaises(ValueError):host.installer_action(options)
                options.action='upload-installer';record['cloud_origin_configured']=False;(release/'installer-release.json').write_text(json.dumps(record));cli.reset_mock()
                with self.assertRaises(ValueError):host.installer_action(options)
                cli.assert_not_called()

if __name__=='__main__':unittest.main(verbosity=2)
