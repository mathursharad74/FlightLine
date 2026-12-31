"""Verify copied scenery against the previously accepted full-file manifest."""
from pathlib import Path
import hashlib,json,concurrent.futures as cf,collections
r=Path(__file__).resolve().parents[1]
b=r/'WindowsBuild-Density-Candidate/Flightline'
out=r/'Saved/Validation/Density-20261216'
previous=json.loads((r/'Saved/Validation/AllTowns-20261215/staged-city-audit.json').read_text())
assert previous['passed'] and previous['files']==121565
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def check(row):
 p=b/'SceneryRuntime/RegionalCities'/row['file']
 assert p.stat().st_size==row['bytes'] and sha(p)==row['sha256'],row['file']
 return row['bytes']
rows=iter(previous['entries']);count=total=0
with cf.ThreadPoolExecutor(max_workers=8) as pool:
 pending=collections.deque()
 for _ in range(32):
  row=next(rows,None)
  if row is not None:pending.append(pool.submit(check,row))
 while pending:
  total+=pending.popleft().result();count+=1
  if count%20000==0:print('Verified copied files',count,flush=True)
  row=next(rows,None)
  if row is not None:pending.append(pool.submit(check,row))
same={}
for rel in ['FdmRuntime/backend.py','FdmRuntime/geography.py']+[p.relative_to(r/'WindowsBuild-VR-Candidate/Flightline').as_posix() for p in (r/'WindowsBuild-VR-Candidate/Flightline/Content/Paks').glob('*') if p.is_file()]:
 same[rel]=sha(b/rel);assert same[rel]==sha(r/'WindowsBuild-VR-Candidate/Flightline'/rel),rel
exe=sha(b/'Binaries/Win64/Flightline.exe');assert exe==sha(r/'Binaries/Win64/Flightline.exe')
j=dict(passed=True,scenery_files=count,scenery_bytes=total,unchanged_cooked_art_and_solver=same,build_sha256=exe,scope='Latest compiled monolithic executable applied to copied accepted cooked assets and fully verified unchanged town database; no art recook')
(out/'package-audit.json').write_text(json.dumps(j,indent=2)+'\n')
print('Density candidate binary, cooked content, solver and all town files verified')
