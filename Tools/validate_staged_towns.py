"""Verify every staged town file, with bounded parallel I/O and current manifest checks."""
from pathlib import Path
import hashlib,json,concurrent.futures as cf,collections
r=Path(__file__).resolve().parents[1];a=r/'SceneryRuntime/RegionalCities';b=r/'WindowsBuild-Towns-Candidate/Flightline/SceneryRuntime/RegionalCities';index=json.loads((a/'index.json').read_text(encoding='utf-8'));expected={x['file']:x['sha256'] for x in index['tiles']}
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def check(p):
 rel=p.relative_to(a).as_posix();q=b/rel;assert q.is_file(),rel;h=sha(p);assert h==sha(q),rel
 if rel in expected:assert h==expected[rel],rel
 return {'file':rel,'bytes':p.stat().st_size,'sha256':h}
files=iter(sorted(p for p in a.rglob('*') if p.is_file()));rows=[]
with cf.ThreadPoolExecutor(max_workers=8) as pool:
 pending=collections.deque()
 for _ in range(32):
  p=next(files,None)
  if p is not None:pending.append(pool.submit(check,p))
 while pending:
  rows.append(pending.popleft().result())
  if len(rows)%10000==0:print('STAGED_TOWN_FILES_VERIFIED',len(rows),flush=True)
  p=next(files,None)
  if p is not None:pending.append(pool.submit(check,p))
out=r/'Saved/Validation/AllTowns-20261215/staged-city-audit.json';out.write_text(json.dumps({'passed':True,'files':len(rows),'bytes':sum(x['bytes'] for x in rows),'entries':rows},indent=2),encoding='utf-8');print('Staged town files verified:',len(rows),flush=True)
