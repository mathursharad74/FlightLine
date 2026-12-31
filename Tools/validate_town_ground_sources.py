"""Independent source-raster spot checks for rural town placement, not survey certification."""
from pathlib import Path
import sys,json,math
r=Path(__file__).resolve().parents[1];sys.path.insert(0,str(r/'Tools/CityPython'))
import numpy as np,rasterio
from rasterio.warp import transform
core=r/'SceneryRuntime/Northeast';extra=r/'SceneryRuntime/RegionalCities/Ground';rows={}
for root in [core,extra]:
 for q in json.loads((root/'index.json').read_text(encoding='utf-8'))['tiles']:rows[tuple(q['key'])]=(root,q)
cases=json.loads((r/'SourceAssets/RegionalTowns/acceptance-cases.json').read_text(encoding='utf-8'))['cases'];results=[]
for c in cases:
 lat,lon=c['lat'],c['lon'];key=(math.floor(lon*8),math.floor(lat*8));root,q=rows[key];a=np.fromfile(root/q['file'],dtype='<f4').reshape(451,451);u=(lon-key[0]/8)*3600;v=(lat-key[1]/8)*3600;x=min(449,int(u));y=min(449,int(v));du,dv=u-x,v-y;z=float(a[y,x]*(1-du)*(1-dv)+a[y,x+1]*du*(1-dv)+a[y+1,x]*(1-du)*dv+a[y+1,x+1]*du*dv);assert math.isfinite(z),(c['label'],'nodata')
 source=r/q['source_file'] if q.get('source_file') else r/'SourceAssets/Northeast/usgs-1arcsecond'/f"USGS_1_n{math.floor(lat)+1:02d}w{abs(math.floor(lon)):03d}.tif"
 if not source.exists():source=r/'SourceAssets/Northeast/usgs-1arcsecond'/source.name
 with rasterio.open(source) as ds:
  assert ds.crs and ds.transform!=rasterio.Affine.identity(),str(source);xx,yy=transform(4326,ds.crs,[lon],[lat]);raw=float(next(ds.sample([(xx[0],yy[0])]))[0]);assert raw!=ds.nodata and math.isfinite(raw);error=abs(raw-z);assert error<50,(c['label'],raw,z)
 results.append({'town':c['label'],'source_pixel_height_m':raw,'native_interpolated_height_m':z,'absolute_difference_m':error,'datum':q.get('vertical_datum','NAVD88'),'source':str(source.relative_to(r))})
out=r/'Saved/Validation/AllTowns-20261215';out.mkdir(parents=True,exist_ok=True);(out/'ground-source-holdouts.json').write_text(json.dumps({'passed':True,'cases':results,'tolerance_m':50,'limits':'Nearest original16/30m source pixel versus native resampled/bilinear grid, conservative mountainous tolerance; no independent survey or datum-conversion claim'},indent=2),encoding='utf-8');print(json.dumps(results,indent=2))

