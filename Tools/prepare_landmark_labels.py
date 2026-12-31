from pathlib import Path
import urllib.request,zipfile,io,json,hashlib,math
import numpy as np
R=Path('.');src=R/'SourceAssets/Northeast/landmarks';src.mkdir(parents=True,exist_ok=True);p=src/'US.zip';url='https://download.geonames.org/export/dump/US.zip'
if not p.exists():urllib.request.urlretrieve(url,p)
rows=[];elev=R/'SceneryRuntime/Northeast/elevation';cache={}
def height(la,lo):
 k=(math.floor(lo*8),math.floor(la*8));f=elev/f'{k[0]}_{k[1]}.f32'
 if not f.exists():return None
 if k not in cache:
  if len(cache)>=8:cache.pop(next(iter(cache)))
  cache[k]=np.fromfile(f,dtype='<f4').reshape(451,451)
 a=cache[k];u=(lo-k[0]/8)*3600;v=(la-k[1]/8)*3600;x=min(449,max(0,int(u)));y=min(449,max(0,int(v)));t=u-x;s=v-y;b=a[y:y+2,x:x+2]
 return float((b[0,0]*(1-t)+b[0,1]*t)*(1-s)+(b[1,0]*(1-t)+b[1,1]*t)*s) if np.isfinite(b).all() else None
with zipfile.ZipFile(p) as z:
 for b in z.open('US.txt'):
  f=b.decode('utf-8').rstrip('\n').split('\t')
  if len(f)<19 or f[10] not in {'MA','VT','NH','NY'} or f[7] not in {'MT','PK','STDM'}:continue
  # Exclude explicit historical entries and known superseded Boston-area stadium names.
  if '(historical)' in f[1].lower() or (f[10]=='MA' and f[1] in {'Boston Garden','Schaefer Stadium'}):continue
  la,lo=float(f[4]),float(f[5]);h=height(la,lo)
  if h is None:continue
  rows.append({'id':'geonames:'+f[0],'name':f[1],'kind':'stadium' if f[7]=='STDM' else 'mountain','state':f[10],'lat':la,'lon':lo,'height_m_navd88':h,'source_code':f[7],'source_modified':f[18]})
d={'schema':1,'source_url':url,'source_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'license':'Creative Commons Attribution4.0 https://creativecommons.org/licenses/by/4.0/','attribution':'GeoNames https://www.geonames.org/ ; filtered and enriched with existing USGS3DEP native-grid elevations','scope':'MA VT NH NY point features MT/PK/STDM; catalogue is not a completeness/current-brand or detailed-art guarantee','features':rows}
out=R/'SceneryRuntime/Northeast/landmarks.json';out.write_text(json.dumps(d,indent=2),encoding='utf-8');print('LANDMARKS',len(rows),{k:sum(r['kind']==k for r in rows) for k in ['mountain','stadium']});print([r['name'] for r in rows if r['kind']=='stadium' and r['state']=='MA'][:35]);(src/'provenance.json').write_text(json.dumps({k:v for k,v in d.items() if k!='features'},indent=2),encoding='utf-8')
