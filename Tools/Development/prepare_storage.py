"""Materialize a small, independent authoring seed; never duplicate bulk scenery."""
from pathlib import Path
import json, shutil, sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from backup_source import STORAGE_ID, atomic_json, checked_copy, inventory, verify_stable, no_link

PROJECT = Path(__file__).resolve().parents[2]

def main():
    # Fixed workspace-owned target, never a computed drive-wide copy/delete.
    expected = Path('C:/Users/Bose/Documents/Codex/FlightlineShared')
    root = expected; no_link(root)
    root.mkdir(exist_ok=True)
    marker = root / 'host-storage-id.json'
    if marker.exists() and json.loads(marker.read_text())['id'] != STORAGE_ID: raise ValueError('different storage ownership')
    if not marker.exists() and any(root.iterdir()): raise ValueError('refusing unowned nonempty storage directory')
    atomic_json(marker, {'id': STORAGE_ID, 'project': str(PROJECT)})
    seed = root / 'SourceSeed'; seed.mkdir(exist_ok=True)
    records, stamps = inventory(PROJECT)
    total = sum(r['bytes'] for r in records.values())
    if total > 1_000_000_000: raise ValueError('seed exceeded1GB; review authoring selection')
    if shutil.disk_usage(root).free < total + 5_000_000_000: raise OSError('insufficient free space; no existing data removed')
    for name, record in records.items():
        dest = seed / name; dest.parent.mkdir(parents=True, exist_ok=True); no_link(dest)
        if dest.exists():
            from backup_source import digest
            if dest.stat().st_size == record['bytes'] and digest(dest) == record['sha256']: continue
            dest.unlink()  # This is only the owned, regenerated SourceSeed copy.
        checked_copy(PROJECT / name, dest, record)
    verify_stable(PROJECT, stamps)
    readme = seed / 'MOVE-TO-GAMEPC.txt'
    readme.write_text('Copy/run Tools\\Development\\Setup-GamePC.cmd on gamePC. The script creates a NEW local workspace, verifies the source seed and runs a backup/restore check. Authenticate to this host with its Windows account password, not a Windows Hello PIN. No password is saved by these scripts. Bulk geographic SourceAssets remain on \\\\192.168.1.5\\FlightlineAssets. Install matching Unreal/C++ tools separately.\n', encoding='utf-8')
    from backup_source import digest
    records[readme.name] = {'bytes': readme.stat().st_size, 'sha256': digest(readme)}
    instructions = seed / 'AGENTS.md'
    instructions.write_text('''# Flightline development on gamePC
Read Docs/FlightGear-Parity/START-HERE.md, STATUS.json,
Specifications/GAMEPC-DEVELOPMENT.md and Tools/Scenery/SKILL.md before changes.
This local directory is the authoring checkout. The storage host retains bulk
scenery and source assets; it is not the build/render filesystem. Engine and
toolchain paths must be detected locally. Preserve local Saved/calibration and
cache state. Do not copy the storage PC joystick calibration or AWS credentials.
Use editor/local Development builds for iteration; do not reinstall NSIS per edit.
Use Tools/Development/Backup-Now.cmd for versioned authoring backup. Check
Saved/DevelopmentStorage/last-backup.json and last-backup-error.json; a configured
schedule does not prove a completed backup. The seed omits geographic archives,
generated build history and machine-specific tool distributions. Do not assume
the old hardcoded script paths work or that prior host VR results qualify gamePC.
''', encoding='utf-8')
    records[instructions.name] = {'bytes': instructions.stat().st_size, 'sha256': digest(instructions)}
    atomic_json(seed / 'authoring-manifest.json', {'schema': 1, 'files': records, 'bytes': sum(r['bytes'] for r in records.values()), 'bulk_assets': r'\\192.168.1.5\FlightlineAssets', 'excluded': ['personal Saved and calibration', 'AWS credentials/session', 'build/cache/history', 'bulk geographic SourceAssets', 'machine-specific tool distributions']})
    backup = root / 'Backups'; backup.mkdir(exist_ok=True)
    atomic_json(backup / 'storage-id.json', {'id': STORAGE_ID, 'reserve_bytes': 5_000_000_000, 'object_quota_bytes': 10_000_000_000})
    activation=PROJECT/'Saved/DevelopmentStorage/sharing-status.json'
    active=bool(json.loads(activation.read_text(encoding='utf-8-sig')).get('enabled')) if activation.exists() else False
    report = {'storage_root': str(root), 'source_seed': str(seed), 'seed_files': len(records), 'seed_bytes': sum(r['bytes'] for r in records.values()), 'backups': str(backup), 'assets_original': str(PROJECT/'SourceAssets'), 'shares_active': active, 'other_pc_tested': False}
    atomic_json(PROJECT / 'Saved/DevelopmentStorage/preparation.json', report)
    print(json.dumps(report, indent=2))

if __name__ == '__main__': main()
