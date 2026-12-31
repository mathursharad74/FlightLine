"""Offline NASA true-color preparation. No code in this module runs in the game."""
from pathlib import Path
from functools import lru_cache
import concurrent.futures as cf
import hashlib, io, json, math, sys, time, urllib.request
import xml.etree.ElementTree as ET

BASE = 'https://gibs.earthdata.nasa.gov/wmts/epsg4326/best'
LAYER = 'BlueMarble_NextGeneration'
NS = {'w': 'http://www.opengis.net/wmts/1.0', 'o': 'http://www.opengis.net/ows/1.1'}

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def write(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    q = p.with_suffix(p.suffix + '.tmp')
    q.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
    q.replace(p)

def fetch(url, path):
    if path.exists():
        return path.read_bytes()
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=40) as r:
                body = r.read()
            path.parent.mkdir(parents=True, exist_ok=True)
            q = path.with_suffix(path.suffix + '.tmp')
            q.write_bytes(body)
            q.replace(path)
            return body
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)

def inventory(root):
    keys = set()
    for rel in ['Northeast/index.json', 'RegionalCities/Ground/index.json']:
        j = json.loads((root / 'SceneryRuntime' / rel).read_text(encoding='utf-8-sig'))
        assert j['complete_acquisition'], rel
        keys.update(tuple(r['key']) for r in j['tiles'])
    return sorted(keys)

def prepare(root, cfg, audit=False):
    sys.path.insert(0, str(root / 'Tools/CityPython'))
    import numpy as np
    from PIL import Image
    out = root / 'SceneryRuntime/TerrainColor'
    source = root / 'SourceAssets/TerrainColor'
    source.mkdir(parents=True, exist_ok=True)
    keys = inventory(root)
    if audit:
        j = json.loads((out / 'index.json').read_text())
        assert j['complete'] and j['regions'] == cfg['regions']
        assert sha(source / 'capabilities.xml') == j['capabilities_sha256']
        assert {tuple(r['key']) for r in j['tiles']} == set(keys)
        for r in j['tiles']:
            p = out / r['file']
            assert sha(p) == r['sha256'] and Image.open(p).size == (32, 32), p
        for r in j['source_tiles']:
            assert sha(source / r['file']) == r['sha256']
        report = dict(passed=True, tiles=len(keys), source_tiles=len(j['source_tiles']),
                      index_sha256=sha(out / 'index.json'),
                      scope='Source/output integrity and coverage; rendered appearance is a separate check')
        write(root / 'Saved/Validation/TerrainColor-20261217/data-audit.json', report)
        print(json.dumps(report), flush=True)
        return
    body = fetch(BASE + '/1.0.0/WMTSCapabilities.xml', source / 'capabilities.xml')
    xml = ET.fromstring(body)
    layer = next(l for l in xml.findall('.//w:Layer', NS)
                 if l.findtext('o:Identifier', namespaces=NS) == LAYER)
    assert layer.findtext('w:Format', namespaces=NS) == 'image/jpeg'
    matrix = next(m for m in xml.findall('.//w:Contents/w:TileMatrixSet', NS)
                  if m.findtext('o:Identifier', namespaces=NS) == '500m')
    level = matrix.findall('w:TileMatrix', NS)[-1]
    zoom = level.findtext('o:Identifier', namespaces=NS)
    scale = float(level.findtext('w:ScaleDenominator', namespaces=NS))
    step = scale * .00028 / (6378137 * math.pi / 180)
    size = int(level.findtext('w:TileWidth', namespaces=NS))
    assert size == 512 and abs(step * size - 2.25) < 1e-8
    def source_coords(key):
        x, y = key
        # Output samples are geographic pixel centers, north at top.
        lon = x / 8 + (np.arange(32) + .5) / 256
        lat = (y + 1) / 8 - (np.arange(32) + .5) / 256
        return (lon + 180) / step - .5, (90 - lat) / step - .5
    wanted = set()
    for key in keys:
        xs, ys = source_coords(key)
        for yy in (math.floor(ys.min()) // size, (math.floor(ys.max()) + 1) // size):
            for xx in (math.floor(xs.min()) // size, (math.floor(xs.max()) + 1) // size):
                wanted.add((xx, yy))
    def acquire(key):
        x, y = key
        url = f'{BASE}/{LAYER}/default/500m/{zoom}/{y}/{x}.jpeg'
        p = source / f'wmts/{zoom}/{y}/{x}.jpeg'
        b = fetch(url, p)
        with Image.open(io.BytesIO(b)) as im:
            assert im.size == (512, 512) and im.format == 'JPEG'
        return dict(key=list(key), url=url, file=str(p.relative_to(source)).replace('\\', '/'), sha256=sha(p))
    print('TERRAIN_COLOR_SOURCE_PLAN', len(wanted), 'source tiles;', len(keys), 'terrain tiles', flush=True)
    records = []
    with cf.ThreadPoolExecutor(max_workers=3) as pool:
        for i, r in enumerate(pool.map(acquire, sorted(wanted)), 1):
            records.append(r)
            if i % 20 == 0:
                print('TERRAIN_COLOR_DOWNLOADED', i, '/', len(wanted), flush=True)
    @lru_cache(maxsize=64)
    def load(x, y):
        with Image.open(source / f'wmts/{zoom}/{y}/{x}.jpeg') as im:
            return np.asarray(im.convert('RGB')).copy()
    rows = []
    for i, key in enumerate(keys, 1):
        xs, ys = source_coords(key)
        xx, yy = np.meshgrid(xs, ys)
        ix, iy = np.floor(xx).astype(int), np.floor(yy).astype(int)
        fx, fy = xx - ix, yy - iy
        rgb = np.zeros((32, 32, 3), np.float64)
        for dy in (0, 1):
            for dx in (0, 1):
                px, py = ix + dx, iy + dy
                weight = (fx if dx else 1 - fx) * (fy if dy else 1 - fy)
                for ty in np.unique(py // size):
                    for tx in np.unique(px // size):
                        mask = (px // size == tx) & (py // size == ty)
                        samples = load(int(tx), int(ty))[py[mask] % size, px[mask] % size]
                        # Interpolate sRGB imagery in linear light; no artistic tint.
                        v = samples / 255.
                        linear = np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)
                        rgb[mask] += linear * weight[mask, None]
        srgb = np.where(rgb <= .0031308, rgb * 12.92, 1.055 * rgb ** (1 / 2.4) - .055)
        p = out / f'tiles/{key[0]}_{key[1]}.png'
        p.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(np.rint(srgb * 255).clip(0, 255).astype('uint8')).save(p)
        rows.append(dict(key=list(key), file=f'tiles/{p.name}', sha256=sha(p)))
        if i % 4000 == 0:
            print('TERRAIN_COLOR_BAKED', i, '/', len(keys), flush=True)
    write(out / 'index.json', dict(schema=1, complete=True, regions=cfg['regions'],
        source=LAYER, source_year=2004, source_resolution_m=500,
        source_service=BASE, source_matrix='500m', source_level=zoom,
        source_degrees_per_pixel=step, output_pixels=32, output_degrees_per_tile=.125,
        orientation='north at top; pixel-center sampling; sRGB; linear-light bilinear resampling',
        attribution='NASA Earth Observatory; imagery services NASA GIBS / ESDIS',
        reference='https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/',
        scope='Historical static true-color satellite composite; broad regional color, not current or high-resolution orthoimagery. Existing MassGIS photography has priority. No runtime downloads.',
        capabilities_sha256=sha(source / 'capabilities.xml'), source_tiles=records, tiles=rows))
    print('TERRAIN_COLOR_READY', len(rows), flush=True)
