"""Offline MassDOT 2D bridge alignments plus explicitly inferred visual elevations."""
from pathlib import Path
import json,math,hashlib
from collections import OrderedDict,defaultdict
import numpy as np
from pyproj import CRS,Transformer
from shapely.geometry import LineString
from shapely.ops import linemerge,unary_union
R=Path(__file__).resolve().parents[1];root=R/'SourceAssets/Massachusetts/vectors/raw/bridges';out=R/'SceneryRuntime/Northeast/ma-vectors/bridges.json'
crs=CRS.from_proj4('+proj=aeqd +lat_0=42.35105816666667 +lon_0=-71.01179388888889 +datum=WGS84 +units=m');to=Transformer.from_crs(4326,crs,always_xy=True);back=Transformer.from_crs(crs,4326,always_xy=True)
cache=OrderedDict()
def height(x,y):
 lo,la=back.transform(x,y+800);key=(math.floor(lo*8),math.floor(la*8));p=R/f'SceneryRuntime/Northeast/elevation/{key[0]}_{key[1]}.f32'
 if not p.exists():return None
 if key not in cache:
  if len(cache)>=12:cache.popitem(last=False)
  cache[key]=np.fromfile(p,dtype='<f4').reshape(451,451)
 a=cache[key];u=(lo-key[0]/8)*3600;v=(la-key[1]/8)*3600;ix=min(449,max(0,int(u)));iy=min(449,max(0,int(v)));b=a[iy:iy+2,ix:ix+2];u-=ix;v-=iy
 return float((b[0,0]*(1-u)+b[0,1]*u)*(1-v)+(b[1,0]*(1-u)+b[1,1]*u)*v) if np.isfinite(b).all() else None
rows=[]
for p in sorted(root.glob('*.json')):rows+=json.loads(p.read_text())['features']
groups=defaultdict(list)
for f in rows:
 a=f['attributes'];carried=(a.get('FacilityCarried') or '').strip()
 if not carried.startswith(('HWY','ST ','I ','US ')):continue
 groups[a['BIN']].append(f)
features=[]
for bin,items in groups.items():
 named=[x for x in items if 'Zakim' in str(x['attributes'].get('BridgeName'))]
 if named:items=[max(named,key=lambda f:f['attributes']['OBJECTID'])]
 lines=[]
 for f in items:
  for path in (f.get('geometry') or {}).get('paths',[]):
   pts=[(round(to.transform(*p)[0],1),round(to.transform(*p)[1]-800,1)) for p in path]
   if len(pts)>1 and LineString(pts).length>=5:lines.append(LineString(pts))
 if not lines:continue
 union=unary_union(lines);merged=linemerge(union) if union.geom_type=='MultiLineString' else union;paths=list(merged.geoms) if hasattr(merged,'geoms') else [merged]
 a=max(items,key=lambda f:f['attributes']['OBJECTID'])['attributes'];name=(a.get('BridgeName') or '').strip();facility=(a.get('FacilityCarried') or '').strip();water=any('WATER' in str(x['attributes'].get('FeatureIntersected')) or 'CHARLES' in str(x['attributes'].get('FeatureIntersected')) for x in items)
 for part,line in enumerate(paths):
  if line.length<5:continue
  sampled=[line.interpolate(t) for t in np.linspace(0,line.length,max(3,math.ceil(line.length/12)+1))];hs=[height(p.x,p.y) for p in sampled]
  if any(h is None for h in hs):continue
  width=14.4 if facility.startswith(('I ','US ')) else 10.8;kind='girder';deck=max(hs)+ (7.5 if water else 5.5);reference='inferred from native USGS terrain and generic clearance; not surveyed'
  if named:kind='cable';width=55.7;deck=max(14.5,min(22.,max(hs)+2.));reference='MassDOT mainspan227m/width55.7m; designer navigation clearance12.1m; approximate visual datum'
  if 'TOBIN' in name:
   kind=('truss' if bin=='4X4' else 'tobin_upper') if 'UP' in facility or 'SB' in facility else 'tobin_lower';width=13.5;deck=49.5 if kind in {'truss','tobin_upper'} else 42.8;reference='Published135ft main-channel lower-deck clearance; inferred approach profile and upper level'
  # Native abutment terrain anchors with smooth finite approaches; no runtime DEM I/O.
  approach=max(45.,min(700.,(deck-min(hs[0],hs[-1]))/.06));coords=list(line.coords);t0=np.array(coords[1])-coords[0];t0/=np.linalg.norm(t0);t1=np.array(coords[-1])-coords[-2];t1/=np.linalg.norm(t1)
  start=np.array(coords[0])-t0*approach;end=np.array(coords[-1])+t1*approach;ha=height(*start);hb=height(*end)
  if ha is None or hb is None:continue
  features.append({'id':f'MassDOT:{bin}:{part}','bin':bin,'name':name,'carried':facility,'kind':kind,'width_m':width,'deck_m_navd88_inferred':round(deck,3),'length_m':round(line.length,3),'points':[[round(x,3),round(y,3)] for x,y in coords],'approach_m':round(approach,3),'approach_start_height_m':round(ha,3),'approach_end_height_m':round(hb,3),'height_basis':reference,'source_ids':[f['attributes']['OBJECTID'] for f in items]})
# Align the cartographically separated lower deck to the upper deck axis where
# the official level-specific alignments are within30m. Retain the source offset.
upper=[LineString(f['points']) for f in features if f['kind'] in {'truss','tobin_upper'}]
if upper:
 from shapely.geometry import Point
 for f in features:
  if f['kind']!='tobin_lower':continue
  aligned=[];offset=0
  for xy in f['points']:
   p=Point(xy);line=min(upper,key=lambda l:l.distance(p));q=line.interpolate(line.project(p));distance=p.distance(q)
   aligned.append([round(q.x,3),round(q.y,3)] if distance<30 else xy);offset=max(offset,distance if distance<30 else 0)
  if LineString(aligned).length>5:f['points']=aligned;f['stacked_axis_adjustment_max_m']=round(offset,3)
d={'schema':1,'source':'https://gis.massdot.state.ma.us/arcgis/rest/services/Roads/BridgesArcs/FeatureServer/0','credit':'MassDOT / MassGIS, Commonwealth of Massachusetts','coordinates':'WGS84 AEQD Logan north offset-800m; orthometric NAVD88 native terrain','height_limit':'2D official alignments; elevations/widths/approaches generic inferred visual reconstruction except cited landmark dimensions, not survey or navigation clearance certification','references':['https://www.mass.gov/info-details/the-big-dig-tunnels-and-bridges','https://rosalespartners.com/wp-content/uploads/2024/07/Bridges-as-Structural-Art-Preview-5_compressed.pdf','https://www.govinfo.gov/content/pkg/CDOC-113hdoc105/pdf/CDOC-113hdoc105-pt1.pdf'],'features':features}
out.write_text(json.dumps(d,separators=(',',':')),encoding='utf-8');print('BRIDGE_CATALOG',len(features),'styles',dict((k,sum(f['kind']==k for f in features)) for k in ['girder','cable','truss','tobin_upper','tobin_lower']))
report=R/'Saved/Validation/RoadBridges-20261215';report.mkdir(parents=True,exist_ok=True);(report/'bridge-catalog.json').write_text(json.dumps({'features':len(features),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'finite':all(math.isfinite(f['deck_m_navd88_inferred']) for f in features),'scope':d['height_limit']},indent=2),encoding='utf-8')

