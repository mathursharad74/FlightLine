"""Stage a checked offline snapshot of prepared Massachusetts scenery data."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'SourceAssets' / 'Massachusetts'
TARGET = ROOT / 'SceneryRuntime' / 'Massachusetts'

def copy(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)

def stage():
    vectors = SOURCE / 'vectors'
    for folder in ('roads', 'water'):
        for source in (vectors / folder).glob('*.json'):
            copy(source, TARGET / 'vectors' / folder / source.name)
    for name in ('roads-index.json', 'water-index.json', 'municipal-land-mask.json',
                 'building-exclusions.json', 'runway-exclusions.json', 'landcover-classes.json',
                 'source-metadata.json', 'traffic-eligibility.json', 'vector-validation.json',
                 'README.md'):
        copy(vectors / name, TARGET / 'vectors' / name)
    index = json.loads((vectors / 'landcover-index.json').read_text())
    valid = []
    for tile in index['tiles']:
        if tile.get('encoding_version') != 2:
            continue
        source = vectors / tile['file']
        if source.stat().st_size != 512 * 512:
            raise ValueError('Malformed land-cover grid: ' + str(source))
        copy(source, TARGET / 'vectors' / tile['file'])
        valid.append(tile)
    index['tiles'] = valid
    (TARGET / 'vectors' / 'landcover-index.json').write_text(json.dumps(index))
    counts = {'landcover_tiles': len(valid)}
    for dataset in ('elevation', 'imagery'):
        folder = SOURCE / dataset
        index_path = folder / 'index.json'
        if not index_path.exists():
            continue
        index = json.loads(index_path.read_text())
        for tile in index['tiles']:
            source = (folder / tile['file']).resolve()
            if not source.is_relative_to(folder.resolve()):
                raise ValueError('Out-of-dataset path')
            with source.open('rb') as stream:
                digest = hashlib.file_digest(stream, 'sha256').hexdigest()
            if digest != tile['sha256']:
                raise ValueError('Scenery hash mismatch: ' + str(source))
            copy(source, TARGET / dataset / tile['file'])
            for key in ('coverage_file', 'coverage'):
                if isinstance(tile.get(key), str):
                    copy(folder / tile[key], TARGET / dataset / tile[key])
        (TARGET / dataset / 'index.json').write_text(json.dumps(index, indent=2))
        for name in ('README.md', 'source-metadata.json'):
            if (folder / name).exists():
                copy(folder / name, TARGET / dataset / name)
        counts[dataset + '_tiles'] = len(index['tiles'])
        counts[dataset + '_complete'] = index.get('complete', False)
    report = ROOT / 'Saved' / 'Validation' / 'massachusetts-stage.json'
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps(counts, indent=2))
    print(json.dumps(counts))

if __name__ == '__main__':
    stage()
