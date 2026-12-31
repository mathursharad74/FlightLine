"""Versioned authoring snapshots, not a destructive mirror of a game install."""
from pathlib import Path, PurePosixPath
import argparse, datetime, hashlib, json, os, re, shutil, socket, stat, sys, uuid

SCHEMA = 1
STORAGE_ID = 'Flightline-Development-Backup-v1'
FOLDERS = ('Source', 'Config', 'Content', 'FdmRuntime', 'Docs', 'Build', 'Tools')
ART = ('Audio', 'CockpitReferences', 'CockpitTextures', 'DerivedGeometry', 'pbr', 'sky', 'SurfaceTextures')
EXCLUDED = {'__pycache__', '.git', '.aws', '.codex', 'Saved', 'Intermediate', 'Binaries', 'DerivedDataCache', 'node_modules'}
TOOL_EXCLUDED = {'AWSCLI', 'CityPython', 'NSIS', 'SkillPython', 'GitHubCLI'}
ROOT_SUFFIXES = {'.md', '.txt', '.ps1', '.cmd', '.bat', '.uproject', '.json'}

def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda: f.read(1024 * 1024), b''): h.update(b)
    return h.hexdigest()

def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))

def atomic_json(path, value):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        with temp.open('x', encoding='utf-8') as f:
            json.dump(value, f, indent=2); f.write('\n'); f.flush(); os.fsync(f.fileno())
        os.replace(temp, path)
    finally: temp.unlink(missing_ok=True)

def no_link(path):
    p = Path(path)
    if p.is_symlink() or (p.exists() and getattr(p.lstat(), 'st_file_attributes', 0) & 0x400):
        raise ValueError('links/reparse points are excluded: ' + str(p))

def safe_name(name):
    p = PurePosixPath(name)
    return isinstance(name, str) and name == p.as_posix() and not p.is_absolute() and bool(p.parts) and all(
        x not in ('', '.', '..') and not any(c in x for c in ':\\\x00') and not x.endswith((' ', '.'))
        and x.split('.')[0].upper() not in {'CON','PRN','AUX','NUL',*(f'COM{i}' for i in range(1,10)),*(f'LPT{i}' for i in range(1,10))}
        for x in p.parts)

def selected_files(workspace):
    root = Path(workspace).resolve(); no_link(root)
    for p in sorted(root.iterdir()):
        if p.is_file() and (p.suffix.lower() in ROOT_SUFFIXES or p.name in {'.gitignore','.gitattributes'}):
            if p.name in {'dev-settings.json', 'authoring-manifest.json', '.flightline-workspace.json'}: continue
            no_link(p); yield p
    for folder in [*(root / x for x in FOLDERS), *(root / 'SourceAssets' / x for x in ART)]:
        if not folder.exists(): continue
        no_link(folder)
        for parent, dirs, files in os.walk(folder, followlinks=False):
            dirs[:] = sorted(d for d in dirs if d not in EXCLUDED and not (folder.name == 'Tools' and Path(parent) == folder and d in TOOL_EXCLUDED))
            for d in dirs: no_link(Path(parent) / d)
            for name in sorted(files):
                if name.lower().endswith(('.pyc', '.log', '.tmp', '.pem', '.key', '.pfx', '.pdb')) or name in {'.env', 'credentials'}: continue
                p = Path(parent) / name; no_link(p)
                if p.is_file(): yield p
    # Keep authored bake scripts in Git's source-only geographic folders too.
    for p in (root/'SourceAssets').rglob('*'):
        if len(p.relative_to(root/'SourceAssets').parts)>1 and p.relative_to(root/'SourceAssets').parts[0] in ART:continue
        if p.is_file() and p.suffix.lower() in {'.py','.ps1','.cmd','.bat','.sh','.cpp','.h','.cs','.js','.ts'}:
            no_link(p);yield p

def inventory(workspace):
    root = Path(workspace).resolve(); records = {}; stamps = {}
    for p in selected_files(root):
        name = p.relative_to(root).as_posix()
        if not safe_name(name): raise ValueError('unsafe authoring path')
        before = p.stat(); sha = digest(p); after = p.stat()
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns): raise RuntimeError('file changed during scan: ' + name)
        records[name] = {'bytes': after.st_size, 'sha256': sha}; stamps[name] = (after.st_size, after.st_mtime_ns)
    return records, stamps

def verify_stable(workspace, stamps):
    root = Path(workspace).resolve()
    current = {p.relative_to(root).as_posix(): (p.stat().st_size, p.stat().st_mtime_ns) for p in selected_files(root)}
    if current != stamps: raise RuntimeError('authoring files changed during backup; retry after saving')

def require_store(store):
    no_link(Path(store)); store = Path(store).resolve()
    if read_json(store / 'storage-id.json').get('id') != STORAGE_ID: raise ValueError('not an initialized Flightline backup store')
    for name in ('objects', 'clients'): no_link(store / name)
    return store

class Lock:
    def __init__(self, path): self.path = Path(path)
    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True); self.file = self.path.open('a+b'); self.file.seek(0)
        try:
            if self.path.stat().st_size == 0: self.file.write(b'0'); self.file.flush()
            self.file.seek(0)
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(self.file.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.file.close(); raise RuntimeError('another backup is running')
        return self
    def __exit__(self, *args):
        if os.name == 'nt':
            import msvcrt
            self.file.seek(0); msvcrt.locking(self.file.fileno(), msvcrt.LK_UNLCK, 1)
        self.file.close()

def object_path(store, sha):
    if not re.fullmatch('[a-f0-9]{64}', str(sha)): raise ValueError('invalid object hash')
    p = store / 'objects' / sha[:2] / sha
    no_link(p.parent); no_link(p)
    return p

def checked_copy(source, target, record):
    h = hashlib.sha256(); size = 0
    with Path(source).open('rb') as f, Path(target).open('xb') as out:
        for b in iter(lambda: f.read(1024*1024), b''):
            size += len(b)
            if size > record['bytes']: raise ValueError('file grew during copy')
            h.update(b); out.write(b)
        out.flush(); os.fsync(out.fileno())
    if size != record['bytes'] or h.hexdigest() != record['sha256']: raise ValueError('copy hash mismatch')

def snapshot(workspace, store, client, reserve=5_000_000_000, quota=10_000_000_000):
    workspace = Path(workspace).resolve(); store = require_store(store)
    if not (workspace / 'Flightline.uproject').is_file(): raise ValueError('workspace must contain Flightline.uproject')
    if not re.fullmatch('[A-Za-z0-9_-]{1,64}', client): raise ValueError('invalid client name')
    if store == workspace or workspace in store.parents or store in workspace.parents: raise ValueError('backup store and authoring workspace must be separate')
    with Lock(store / 'backup.lock'):
        records, stamps = inventory(workspace)
        if sum(r['bytes'] for r in records.values()) > 4_000_000_000: raise ValueError('authoring snapshot exceeds4GB; review newly selected assets')
        objects = store / 'objects'; objects.mkdir(exist_ok=True)
        used = sum(p.stat().st_size for p in objects.rglob('*') if p.is_file())
        added = 0
        for name, r in records.items():
            p = object_path(store, r['sha256'])
            if p.exists():
                if p.stat().st_size != r['bytes'] or digest(p) != r['sha256']: raise ValueError('stored object corrupted; no new snapshot published')
                continue
            if used + r['bytes'] > quota or shutil.disk_usage(store).free < reserve + r['bytes']: raise OSError('backup storage limit/free-space floor reached; no pruning performed')
            p.parent.mkdir(exist_ok=True)
            temp = p.with_name(p.name + '.' + uuid.uuid4().hex + '.part')
            try:
                checked_copy(workspace / name, temp, r)
                os.replace(temp, p); used += r['bytes']; added += r['bytes']
            finally: temp.unlink(missing_ok=True)
        verify_stable(workspace, stamps)
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '-' + uuid.uuid4().hex[:8]
        path = store / 'clients' / client / 'snapshots' / (stamp + '.json')
        for p in (path.parent.parent, path.parent): no_link(p)
        data = {'schema': SCHEMA, 'client': client, 'id': stamp, 'files': records, 'logical_bytes': sum(r['bytes'] for r in records.values()), 'new_object_bytes': added, 'policy': 'authoring-only-v1; no Saved/calibration/build/cache/geographic archive'}
        atomic_json(path, data)
        return {'snapshot': str(path), 'files': len(records), 'logical_bytes': data['logical_bytes'], 'new_object_bytes': added}

def restore(store, snapshot_file, destination):
    store = require_store(store); original = Path(snapshot_file).absolute()
    original.relative_to(store / 'clients')
    for p in [original, *original.parents]:
        if p == store: break
        no_link(p)
    no_link(Path(destination)); snap = original.resolve(); dest = Path(destination).resolve()
    snap.relative_to(store / 'clients'); no_link(snap)
    if dest == store or store in dest.parents or dest in store.parents: raise ValueError('restore destination overlaps backup store')
    if dest.exists() and any(dest.iterdir()): raise ValueError('restore requires a new empty directory')
    no_link(dest)
    data = read_json(snap); files = data['files']
    if data.get('schema') != SCHEMA or not isinstance(files, dict) or len(files) > 100000: raise ValueError('invalid snapshot')
    total = 0
    for name, r in files.items():
        if not safe_name(name) or not isinstance(r.get('bytes'), int) or r['bytes'] < 0: raise ValueError('unsafe snapshot path/size')
        total += r['bytes']
        if total > 4_000_000_000: raise ValueError('snapshot exceeds supported restore size')
        p = object_path(store, r['sha256'])
        if p.stat().st_size != r['bytes'] or digest(p) != r['sha256']: raise ValueError('corrupt restore object')
    dest.mkdir(parents=True, exist_ok=True)
    for name, r in files.items():
        out = dest.joinpath(*PurePosixPath(name).parts); out.parent.mkdir(parents=True, exist_ok=True)
        checked_copy(object_path(store, r['sha256']), out, r)
    return {'restored_files': len(files), 'destination': str(dest)}

def main():
    p = argparse.ArgumentParser(); sub = p.add_subparsers(dest='action', required=True)
    s = sub.add_parser('snapshot'); s.add_argument('--workspace', required=True); s.add_argument('--store', required=True); s.add_argument('--client', default=socket.gethostname())
    r = sub.add_parser('restore'); r.add_argument('--store', required=True); r.add_argument('--snapshot', required=True); r.add_argument('--destination', required=True)
    a = p.parse_args()
    result = snapshot(a.workspace, a.store, a.client) if a.action == 'snapshot' else restore(a.store, a.snapshot, a.destination)
    print(json.dumps(result, indent=2))

if __name__ == '__main__': main()
