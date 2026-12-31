"""Small packaging contract fixture; never reads/rebuilds the regional dataset."""
from pathlib import Path
import json,tempfile,unittest,zipfile
from publish import build
from cache_service import load_manifest,digest

class PublisherContract(unittest.TestCase):
    def test_roundtrip_native_identity_bootstrap_catalog_and_offline_preservation(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);offline=root/'offline';game=offline/'Flightline';source=game/'SceneryRuntime'
            data={'Northeast/index.json':b'{"fixture":true}',
                  'Northeast/imagery/-569_338.png':b'original image fixture',
                  'Northeast/elevation/-569_338.f32':b'original terrain fixture'}
            for n,b in data.items():
                p=source/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
            exe=game/'Binaries/Win64/Flightline.exe';exe.parent.mkdir(parents=True);exe.write_bytes(b'old offline exe')
            current=root/'cloud-native.exe';current.write_bytes(b'validated cloud native fixture')
            with self.assertRaises(ValueError):build(offline,root/'rejected',root/'bad-install')
            host=root/'host';install=root/'client';build(offline,host,install,runtime_exe=current)
            m=load_manifest(host/'cloud-manifest.json.gz')
            self.assertEqual((install/'Flightline/Binaries/Win64/Flightline.exe').read_bytes(),current.read_bytes())
            self.assertEqual(exe.read_bytes(),b'old offline exe')
            settings=json.loads((install/'cloud-settings.json').read_text())
            self.assertFalse(settings['enabled']);self.assertEqual(settings['origin'],'')
            self.assertEqual(settings['manifest_sha256'],digest(host/'cloud-manifest.json.gz'))
            self.assertEqual(json.loads((install/'Flightline/cloud-source-images.json').read_text())['images'],['SceneryRuntime/Northeast/imagery/-569_338.png'])
            self.assertEqual((install/'Flightline/SceneryRuntime/Northeast/index.json').read_bytes(),data['Northeast/index.json'])
            for ident,c in m['chunks'].items():
                archive=host/c['url'];self.assertEqual(digest(archive),ident)
                with zipfile.ZipFile(archive) as z:
                    for n in c['files']:self.assertEqual(z.read(n),data[n.removeprefix('SceneryRuntime/')])
            self.assertTrue((host/'HOSTING-GUIDE.md').is_file())
            self.assertFalse(json.loads((host/'PUBLISH-REPORT.json').read_text())['uploaded'])

if __name__=='__main__':unittest.main(verbosity=2)
