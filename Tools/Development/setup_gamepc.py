"""One-time authenticated seed copy. Run ON gamePC, not on the storage host."""
from pathlib import Path, PurePosixPath
import argparse, json, os, socket, sys, tempfile
sys.path.insert(0, str(Path(__file__).resolve().parent))
from backup_source import atomic_json, checked_copy, digest, no_link, read_json, safe_name, snapshot, restore

def main():
    p = argparse.ArgumentParser(); p.add_argument('--source', default=r'\\192.168.1.5\FlightlineSource'); p.add_argument('--workspace', default=str(Path.home()/'Documents/FlightlineDev')); p.add_argument('--store', default=r'\\192.168.1.5\FlightlineBackups'); p.add_argument('--client', default=socket.gethostname()); p.add_argument('--resume',action='store_true'); a = p.parse_args()
    if socket.gethostname().lower() == 'bose-lenovo-tst': raise ValueError('run Setup-GamePC on gamePC; this is the storage host')
    source = Path(a.source); dest = Path(a.workspace); no_link(dest)
    if str(dest).startswith('\\\\'): raise ValueError('the active development workspace must be on a local disk')
    continuing = a.resume and (dest/'.flightline-workspace.json').is_file() and read_json(dest/'.flightline-workspace.json').get('owner')=='Flightline-gamePC-development'
    if dest.exists() and any(dest.iterdir()) and not continuing: raise ValueError('choose a new empty workspace; existing files are never overwritten. Use --resume only for a completed managed seed.')
    m = read_json(source/'authoring-manifest.json')
    if m.get('schema') != 1 or len(m['files']) > 20000 or m['bytes'] > 1_000_000_000: raise ValueError('unexpected seed manifest')
    for name, r in m['files'].items():
        if not safe_name(name): raise ValueError('unsafe source path')
        if not isinstance(r['bytes'], int) or r['bytes'] < 0: raise ValueError('invalid source size')
        if len(str(dest/name)) >= 245: raise ValueError('choose a shorter workspace path')
    dest.mkdir(parents=True, exist_ok=True)
    if not continuing:
        print('Copying and verifying '+str(len(m['files']))+' development files to '+str(dest),flush=True)
        for count, (name, r) in enumerate(m['files'].items(),1):
            original = source.joinpath(*PurePosixPath(name).parts); no_link(original)
            out = dest.joinpath(*PurePosixPath(name).parts); out.parent.mkdir(parents=True, exist_ok=True)
            checked_copy(original, out, r)
            if count%250==0:print('Verified files: '+str(count)+' / '+str(len(m['files'])),flush=True)
        atomic_json(dest/'.flightline-workspace.json', {'schema': 1, 'owner': 'Flightline-gamePC-development', 'source_files': len(m['files'])})
        atomic_json(dest/'dev-settings.json', {'schema': 1, 'workspace': str(dest.resolve()), 'backup_store': a.store, 'backup_client': a.client, 'engine_root': r'C:\Program Files\Epic Games\UE_5.8', 'scenery_url': 'http://192.168.1.5:8766/', 'bulk_assets': m['bulk_assets']})
    else:
        cfg=read_json(dest/'dev-settings.json');a.store=cfg['backup_store'];a.client=cfg['backup_client']
    print('Checking the first versioned backup. This can take several minutes over Wi-Fi; keep this window open.',flush=True)
    proof = snapshot(dest, a.store, a.client)
    # Restore only a small independently selected file to prove remote objects,
    # rather than duplicating the whole seed again on gamePC.
    manifest = read_json(proof['snapshot']); selected = 'Flightline.uproject'; record = manifest['files'][selected]
    with tempfile.TemporaryDirectory(prefix='flightline-restore-check-') as tmp:
        out = Path(tmp)/selected
        from backup_source import object_path, require_store
        checked_copy(object_path(require_store(a.store), record['sha256']), out, record)
        if digest(out) != digest(dest/selected): raise ValueError('remote restore comparison failed')
    atomic_json(dest/'Saved/DevelopmentStorage/setup-proof.json', {**proof, 'seed_verified': True, 'remote_project_file_restore_verified': True, 'scheduled_task_installed': False})
    print('Backup and project-file recovery check passed. Registering the current-user background backup task.',flush=True)
    from gamepc_task import install
    install(dest)
    atomic_json(dest/'Saved/DevelopmentStorage/setup-proof.json', {**proof, 'seed_verified': True, 'remote_project_file_restore_verified': True, 'scheduled_task_installed': True})
    print(json.dumps({'workspace': str(dest), 'backup': proof, 'next': 'Open this local folder in Codex. Current-user automatic backups run every five minutes while signed in; Flightline play defers them.'}, indent=2))

if __name__ == '__main__': main()
