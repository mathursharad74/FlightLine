"""Stage raw assets and verify source hashes; no Unreal installation required."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def stage(native, project):
    source = native / 'assets'
    target = project / 'SourceAssets'
    target.mkdir(parents=True, exist_ok=True)
    textures = []
    for image in sorted(source.rglob('*')):
        if image.suffix.lower() not in ('.jpg', '.png', '.hdr'):
            continue
        relative = image.relative_to(source)
        category = relative.parts[0]
        if category not in ('aerial', 'pbr', 'sky'):
            continue
        role = 'normal' if '-normal' in image.stem else 'roughness' if '-roughness' in image.stem else 'sky' if category == 'sky' else 'color'
        destination = target / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(image, destination)
        textures.append(dict(file=relative.as_posix(), sha256=digest(destination), bytes=destination.stat().st_size,
                             role=role, name='T_' + re.sub(r'[^A-Za-z0-9_]', '_', image.stem),
                             destination='/Game/Flightline/' + category.title(),
                             rights='CC0-1.0' if category in ('pbr', 'sky') else 'MassGIS imagery; preserve geographic attribution'))
    for name in ('aerial.json', 'buildings.json'):
        shutil.copy2(source / name, target / name)
    for category in ('pbr', 'sky'):
        for name in ('manifest.json', 'ATTRIBUTION.md'):
            shutil.copy2(source / category / name, target / category / name)
        records = json.loads((target / category / 'manifest.json').read_text('utf-8-sig'))
        for record in records if isinstance(records, list) else [records]:
            if digest(target / category / record['file']) != record['sha256']:
                raise ValueError('Published source manifest mismatch: ' + record['file'])
    aerial = json.loads((target / 'aerial.json').read_text('utf-8-sig'))
    for tile in aerial:
        if not (target / tile['file']).is_file():
            raise ValueError('Missing aerial image: ' + tile['file'])
        for piece in tile['pieces']:
            if piece['x0'] >= piece['x1'] or piece['z0'] >= piece['z1']:
                raise ValueError('Invalid aerial geometry')
    buildings = json.loads((target / 'buildings.json').read_text('utf-8-sig'))
    if any(len(b['points']) < 3 or b['height'] < 0 for b in buildings):
        raise ValueError('Invalid building geometry')
    manifest = dict(schema=1, imported_in_unreal=False, textures=textures, aerial_tiles=len(aerial),
                    building_parts=len(buildings), coordinate_conversion='Godot metres (east,up,south) to Unreal centimetres (north,east,up): (-z*100,x*100,y*100)',
                    geometry=[dict(file=name, sha256=digest(target / name)) for name in ('aerial.json','buildings.json')])
    (target / 'migration-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(staged=True, textures=len(textures), aerial_tiles=len(aerial), building_parts=len(buildings), source_hashes_verified=True, unreal_import_executed=False)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--native', type=Path, default=Path(__file__).resolve().parents[2] / 'Flightline-Native')
    parser.add_argument('--project', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    stage(args.native.resolve(), args.project.resolve())
