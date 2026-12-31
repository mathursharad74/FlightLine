"""Verify staged offline city assets match the reviewed source dataset."""
from pathlib import Path
import hashlib,json
r=Path(__file__).resolve().parents[1]
a=r/'SceneryRuntime/RegionalCities';b=r/'WindowsBuild-Cities-Candidate/Flightline/SceneryRuntime/RegionalCities'
rows=[]
for p in sorted(a.rglob('*')):
 if not p.is_file():continue
 q=b/p.relative_to(a)
 assert q.is_file(),str(q)
 sha=lambda f:hashlib.file_digest(f.open('rb'),'sha256').hexdigest()
 h=sha(p);assert h==sha(q),str(q)
 rows.append({'file':p.relative_to(a).as_posix(),'bytes':p.stat().st_size,'sha256':h})
out=r/'Saved/Validation/MajorCities-20261215/staged-city-audit.json'
out.write_text(json.dumps({'passed':True,'files':len(rows),'bytes':sum(x['bytes'] for x in rows),'entries':rows},indent=2),encoding='utf-8')
print('Staged city files verified:',len(rows))
