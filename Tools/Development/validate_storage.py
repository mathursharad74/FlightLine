"""Real host baseline/restore proof, optionally over authenticated SMB."""
from pathlib import Path
import argparse, json, sys, tempfile, uuid
sys.path.insert(0,str(Path(__file__).resolve().parent))
from backup_source import atomic_json, digest, inventory, read_json, restore, snapshot

def main():
    p=argparse.ArgumentParser();p.add_argument('--smb',action='store_true');a=p.parse_args()
    project=Path(__file__).resolve().parents[2];storage=Path('C:/Users/Bose/Documents/Codex/FlightlineShared')
    source=Path(r'\\192.168.1.5\FlightlineSource') if a.smb else storage/'SourceSeed'
    store=Path(r'\\192.168.1.5\FlightlineBackups') if a.smb else storage/'Backups'
    m=read_json(source/'authoring-manifest.json')
    for name,r in m['files'].items():
        if (source/name).stat().st_size!=r['bytes'] or digest(source/name)!=r['sha256']:raise ValueError('seed changed: '+name)
    if a.smb:
        probe=source/('__flightline_write_probe_'+uuid.uuid4().hex+'.txt')
        try:
            with probe.open('x') as f:f.write('read-only permission check')
        except PermissionError:pass
        else:
            probe.unlink();raise ValueError('source share unexpectedly allowed writes')
    proof=snapshot(source,store,'StorageHostBaseline')
    evidence=project/'Saved/DevelopmentStorage';evidence.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='restore-proof-',dir=evidence) as temporary:
        restored=Path(temporary)/'Restored';result=restore(store,proof['snapshot'],restored)
        original,_=inventory(source);copied,_=inventory(restored)
        if original!=copied:raise ValueError('full baseline restore differs')
    warm=snapshot(source,store,'StorageHostBaseline')
    if warm['new_object_bytes']!=0:raise ValueError('unchanged real snapshot was not deduplicated')
    report={'host_only':True,'other_pc_tested':False,'transport':'authenticated_SMB_host_loopback' if a.smb else 'local_filesystem', 'seed_manifest_verified_files':len(m['files']), 'baseline':proof,'full_restore_verified_files':result['restored_files'],'unchanged_snapshot_new_bytes':warm['new_object_bytes'],'read_only_source_write_denied':bool(a.smb)}
    atomic_json(evidence/('smb-validation.json' if a.smb else 'local-validation.json'),report)
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
