"""Compact the reproducible derived building database provenance; retain verifiable contents."""
from pathlib import Path
import gzip,hashlib,json
R=Path(__file__).resolve().parents[1];O=R/'SceneryRuntime/RegionalCities';p=O/'building-provenance.jsonl';z=p.with_suffix(p.suffix+'.gz');h=hashlib.sha256();size=0
with p.open('rb') as src,gzip.open(z.with_suffix('.partial'),'wb',compresslevel=1) as dest:
 while b:=src.read(4*1024*1024):h.update(b);size+=len(b);dest.write(b)
check=hashlib.sha256()
with gzip.open(z.with_suffix('.partial'),'rb') as f:
 while b:=f.read(4*1024*1024):check.update(b)
assert check.hexdigest()==h.hexdigest();z.with_suffix('.partial').replace(z);(O/'provenance-index.json').write_text(json.dumps({'file':z.name,'uncompressed_bytes':size,'uncompressed_sha256':h.hexdigest(),'compressed_sha256':hashlib.sha256(z.read_bytes()).hexdigest(),'format':'One independently source-attributed building part per JSONL line; gzip1'},indent=2),encoding='utf-8');p.unlink();print('PROVENANCE_COMPRESSED',size,z.stat().st_size,flush=True)
