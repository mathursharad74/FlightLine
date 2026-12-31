from pathlib import Path
import sys,json,hashlib
r=Path(__file__).resolve().parents[1];sys.path.insert(0,str(r/'Tools/CityPython'));import rasterio
from rasterio.warp import transform_bounds,transform
from rasterio.windows import from_bounds
s=r/'SourceAssets/RegionalTowns';bounds=(-61.147,47.836,-61.142,47.840)
for coll in ['hrdem-mosaic-1m','mrdem-30']:
 j=json.loads((s/(coll+'-brion-search.json')).read_text(encoding='utf-8'));feature=j['response']['features'][0];url=feature['assets']['dtm']['href'];p=s/'ground-sources'/(coll+'-bird-rock-dtm.tif')
 with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT=90):
  with rasterio.open('/vsicurl/'+url) as ds:
   b=transform_bounds(4326,ds.crs,*bounds,densify_pts=21);w=from_bounds(*b,ds.transform).round_offsets().round_lengths();a=ds.read(1,window=w);profile=ds.profile;profile.update(height=a.shape[0],width=a.shape[1],transform=ds.window_transform(w),compress='deflate',driver='GTiff');profile.pop('blockxsize',None);profile.pop('blockysize',None)
   with rasterio.open(p,'w',**profile) as out:out.write(a,1)
   xx,yy=transform(4326,ds.crs,[-61.14456931,-61.14506110],[47.83796132,47.83779655]);values=[float(v[0]) for v in ds.sample(zip(xx,yy))];print(coll,values,'nodata',ds.nodata,flush=True)
 p.with_suffix('.source.json').write_text(json.dumps({'url':url,'collection':coll,'stac_item':feature['id'],'stac_datetime':feature['properties'].get('datetime'),'license':'Open Government Licence Canada; consult pinned STAC collection and product metadata','source_crs':'EPSG3979','sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'samples':values,'nodata':float(profile['nodata'])},indent=2),encoding='utf-8')
