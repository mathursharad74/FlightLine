"""Four-state integrity, complete adjacency, source and geodesy holdout audit.
USGS dynamic identify is an independent request, not independent survey truth.
"""
from pathlib import Path
import sys,json,hashlib,math,urllib.request,urllib.parse,concurrent.futures as cf,time
import numpy as np
from shapely.geometry import shape,Point
import rasterio
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'FdmRuntime'));import geography
from pyproj import CRS,Transformer
P=R/'SceneryRuntime/Northeast';OUT=R/'Saved/Validation/Northeast-20261215';OUT.mkdir(parents=True,exist_ok=True)
m=json.loads((P/'index.json').read_text());rows={tuple(r['key']):r for r in m['tiles']}
def load(k):return np.fromfile(P/rows[k]['file'],dtype='<f4').reshape(451,451)
fail=[];seams=[];coverage={s:{'land_nodes':0,'valid_land_nodes':0,'missing_land_nodes':0,'tiles':0} for s in m['states']};hold=[]
features=json.loads((R/'SourceAssets/Northeast/census-2026-states.geojson').read_text())['features'];polys={f['properties']['STUSAB']:shape(f['geometry']) for f in features}
for key,r in rows.items():
 b=(P/r['file']).read_bytes();maskfile=P/r['landmask_file'];mb=maskfile.read_bytes()
 if len(b)!=451*451*4 or hashlib.sha256(b).hexdigest()!=r['sha256']:fail.append({'tile':key,'reason':'elevation integrity'})
 if len(mb)!=451*451 or hashlib.sha256(mb).hexdigest()!=r['landmask_sha256']:fail.append({'tile':key,'reason':'coast mask integrity'})
 a=np.frombuffer(b,dtype='<f4').reshape(451,451);land=np.frombuffer(mb,dtype='u1').reshape(451,451)>0
 for s in r['states']:
  c=coverage[s];c['tiles']+=1;c['land_nodes']+=int(land.sum());c['valid_land_nodes']+=int((land&np.isfinite(a)).sum());c['missing_land_nodes']+=int((land&~np.isfinite(a)).sum())
 for dx,dy,axis in [(1,0,'east'),(0,1,'north')]:
  n=(key[0]+dx,key[1]+dy)
  if n not in rows:continue
  other=load(n);u,v=(a[:,-1],other[:,0]) if dx else (a[-1,:],other[0,:]);valid=np.isfinite(u)&np.isfinite(v);delta=np.abs(u[valid]-v[valid]);seams.append({'a':key,'b':n,'axis':axis,'max_m':float(delta.max()) if len(delta) else None,'valid':int(valid.sum()),'nodata_disagreement':int((np.isfinite(u)!=np.isfinite(v)).sum())})
for s,c in coverage.items():c['coverage_fraction_land_nodes']=c['valid_land_nodes']/max(1,c['land_nodes']);c['note']='Tile-associated counts include shared border and context nodes; not an exact square-km or unique-state land-area measurement'
# Stratified geographic targets, select closest measured-land grid node per cell.
for s,poly in polys.items():
 x0,y0,x1,y1=poly.bounds;sites=[]
 for j in range(5):
  for i in range(4):
   lon=x0+(i+.5)*(x1-x0)/4;lat=y0+(j+.5)*(y1-y0)/5;candidates=[]
   for k,r in rows.items():
    if s not in r['states']:continue
    cl=(k[0]+.5)/8;ca=(k[1]+.5)/8
    if poly.covers(Point(cl,ca)):candidates.append(((cl-lon)**2+(ca-lat)**2,k))
   if not candidates:continue
   _,k=min(candidates);a=load(k);land=np.fromfile(P/rows[k]['landmask_file'],dtype='u1').reshape(451,451)>0;ys,xs=np.nonzero(np.isfinite(a)&land)
   if not len(xs):continue
   dist=(xs-225)**2+(ys-225)**2;at=int(dist.argmin());x,y=int(xs[at]),int(ys[at]);lo=k[0]/8+x/3600;la=k[1]/8+y/3600
   if any(abs(la-t['lat'])+abs(lo-t['lon'])<1e-9 for t in sites):
    at=int(np.argsort(dist)[min(len(dist)-1,1000+i+j*4)]);x,y=int(xs[at]),int(ys[at]);lo=k[0]/8+x/3600;la=k[1]/8+y/3600
   sites.append({'state':s,'name':f'{s}-stratum-{j}-{i}','lat':la,'lon':lo,'runtime_node_m':float(a[y,x])})
 while len(sites)<20:
  k=next(k for k,r in sorted(rows.items()) if s in r['states'] and r['valid_samples']>0 and all(tuple(t.get('fallback_tile',[]))!=k for t in sites))
  a=load(k);land=np.fromfile(P/rows[k]['landmask_file'],dtype='u1').reshape(451,451)>0;ys,xs=np.nonzero(np.isfinite(a)&land)
  found=False
  for at in range(0,len(xs),max(1,len(xs)//50)):
   x,y=int(xs[at]),int(ys[at]);lo=k[0]/8+x/3600;la=k[1]/8+y/3600
   if poly.covers(Point(lo,la)) and not any(abs(la-t['lat'])+abs(lo-t['lon'])<1e-9 for t in sites):sites.append({'state':s,'name':f'{s}-extra-{len(sites)}','lat':la,'lon':lo,'runtime_node_m':float(a[y,x]),'fallback_tile':list(k)});found=True;break
  if not found:
   # Skip empty legal-water/context tiles deterministically.
   for r0 in rows.values():
    if r0['key']==list(k):r0['valid_samples']=0;break
 hold+=sites
# Summit height compared with published summit and1km local maximum, no forced edits.
peaks=[('Greylock','MA',42.6376,-73.1661,3491*.3048),('Washington','NH',44.2706,-71.3033,6288*.3048),('Mansfield','VT',44.5438,-72.8143,4393*.3048),('Marcy','NY',44.1127,-73.9237,5344*.3048)]
summits=[]
for name,state,la,lo,published in peaks:
 k=(math.floor(lo*8),math.floor(la*8));a=load(k);x=(lo-k[0]/8)*3600;y=(la-k[1]/8)*3600;ix,iy=int(x),int(y);f=x-ix;g=y-iy;h=float(a[iy,ix]*(1-f)*(1-g)+a[iy,ix+1]*f*(1-g)+a[iy+1,ix]*(1-f)*g+a[iy+1,ix+1]*f*g);window=a[max(0,iy-18):min(451,iy+19),max(0,ix-18):min(451,ix+19)];maximum=float(np.nanmax(window));summits.append({'name':name,'state':state,'lat':la,'lon':lo,'sample_m':h,'published_peak_m':published,'local_approx500m_max_m':maximum,'peak_max_difference_m':maximum-published,'note':'Published summit and NAVD88 raster/GNIS coordinates may use different survey datums; local raster max is not a survey measurement'});hold.append({'name':name,'state':state,'lat':la,'lon':lo,'runtime_node_m':h})
cache={}
if (OUT/'data-validation.json').exists():
 for old in json.loads((OUT/'data-validation.json').read_text())['holdouts']:
  if 'usgs_dynamic_m' in old:cache[(old['lat'],old['lon'],old['runtime_node_m'])]=old

def identify(row):
 old=cache.get((row['lat'],row['lon'],row['runtime_node_m']))
 if old is not None:return dict(row,usgs_dynamic_m=old['usgs_dynamic_m'],abs_difference_m=old['abs_difference_m'],reused_source_request_same_session=True)
 q={'f':'json','geometry':json.dumps({'x':row['lon'],'y':row['lat'],'spatialReference':{'wkid':4326}}),'geometryType':'esriGeometryPoint','returnGeometry':'false','returnCatalogItems':'false','renderingRule':json.dumps({'rasterFunction':'None'})};url='https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/identify?'+urllib.parse.urlencode(q)
 for attempt in range(2):
  try:
   with urllib.request.urlopen(url,timeout=20) as res:d=json.load(res)
   value=float(d['value']);return dict(row,usgs_dynamic_m=value,abs_difference_m=abs(value-row['runtime_node_m']))
  except Exception as e:
   if attempt==1:return dict(row,error=str(e))
   time.sleep(1)
with cf.ThreadPoolExecutor(max_workers=4) as pool:hold=list(pool.map(identify,hold))
transform=Transformer.from_crs(4326,CRS.from_proj4(f'+proj=aeqd +lat_0={geography.LAT0} +lon_0={geography.LON0} +ellps=WGS84 +units=m'),always_xy=True);geodesy=[]
for s,p in polys.items():
 x0,y0,x1,y1=p.bounds
 for la in np.linspace(y0,y1,7):
  for lo in np.linspace(x0,x1,7):
   e,n=geography.project(float(la),float(lo));ex,nx=transform.transform(lo,la);back=geography.unproject(e,n);geodesy.append(max(math.hypot(e-ex,n-(nx-800)),abs(back[0]-la)*111320,abs(back[1]-lo)*111320))
maxseam=max((s['max_m'] or 0) for s in seams);report={'pack':m['pack_id'],'integrity_failures':fail,'tiles':len(rows),'per_state':coverage,'all_adjacencies':len(seams),'max_valid_seam_m':maxseam,'seams_over_025m':[s for s in seams if (s['max_m'] or 0)>.25],'seams':seams,'holdouts':hold,'holdout_count':len(hold),'holdout_service_failures':sum('error' in h for h in hold),'summits':summits,'geodesy_points':len(geodesy),'max_proj_reference_or_roundtrip_m':max(geodesy),'limitations':['Native1arcsecond grid (~23–31m); not lidar/survey precision','Height source NAVD88, flat AEQD rendering chart, no ellipsoidal geoid or curved-earth rendering','Holdout service is another USGS source request; not independent surveyed ground truth','Coastline generalized at1:500000 outside MA; source nodata preserved','Per-state node coverage is tile-associated, not exact polygon area','Far LODs reduce mesh sampling; source/native data retained']};(OUT/'data-validation.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:report[k] for k in ['tiles','integrity_failures','all_adjacencies','max_valid_seam_m','holdout_count','holdout_service_failures','summits','max_proj_reference_or_roundtrip_m']},indent=2));
if fail or max(geodesy)>.01:raise SystemExit('Data/geodesy validation failed')
