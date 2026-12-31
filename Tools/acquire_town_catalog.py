from pathlib import Path
import urllib.request,json,hashlib,time
r=Path(__file__).resolve().parents[1];s=r/'SourceAssets/RegionalTowns'
for cc in ['US','CA']:
 p=s/(cc+'.zip');u='https://download.geonames.org/export/dump/'+cc+'.zip'
 if not p.exists():
  with urllib.request.urlopen(u,timeout=120) as src,p.with_suffix('.partial').open('wb') as dst:
   while b:=src.read(1024*1024):dst.write(b)
  p.with_suffix('.partial').replace(p)
 (p.with_suffix('.source.json')).write_text(json.dumps({'url':u,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'license':'CC BY4.0','retrieved_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())},indent=2),encoding='utf-8')
 print(cc,p.stat().st_size,flush=True)
