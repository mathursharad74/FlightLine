"""Independent GDAL resampling reference for NASA tile geography and color."""
from pathlib import Path
import json,math,sys
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'Tools/CityPython'))
import numpy as np
from PIL import Image
from rasterio.warp import reproject,Resampling
from rasterio.transform import from_bounds
j=json.loads((R/'SceneryRuntime/TerrainColor/index.json').read_text())
step=j['source_degrees_per_pixel'];span=512*step;results=[]
for name,lon,lat in [('Boston',-71.009,42.364),('Toronto',-79.3832,43.6532),('Detroit',-83.0458,42.3314),('Mansfield',-72.8143,44.5438),('Quebec',-71.208,46.8139),('NorthOntario',-88.3,51.5),('SourceSeam',-78.75,45.)]:
    x,y=math.floor(lon*8),math.floor(lat*8);west,south=x/8,y/8;east,north=(x+1)/8,(y+1)/8
    # Independent bounds-based mosaic and GDAL transform, with full edge neighbours.
    tx0=math.floor((west+180)/span)-1;ty0=math.floor((90-north)/span)-1
    mosaic=np.zeros((1536,1536,3),np.float64)
    for dy in range(3):
        for dx in range(3):
            p=R/f'SourceAssets/TerrainColor/wmts/7/{ty0+dy}/{tx0+dx}.jpeg'
            if not p.exists():continue
            a=np.asarray(Image.open(p)).astype(float)/255
            mosaic[dy*512:(dy+1)*512,dx*512:(dx+1)*512]=np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
    reference=np.zeros((32,32,3),np.float64)
    transform=from_bounds(-180+tx0*span,90-(ty0+3)*span,-180+(tx0+3)*span,90-ty0*span,1536,1536)
    for c in range(3):
        reproject(mosaic[:,:,c],reference[:,:,c],src_transform=transform,src_crs='EPSG:4326',dst_transform=from_bounds(west,south,east,north,32,32),dst_crs='EPSG:4326',resampling=Resampling.bilinear)
    expected=np.rint(np.where(reference<=.0031308,12.92*reference,1.055*reference**(1/2.4)-.055)*255).clip(0,255)
    actual=np.asarray(Image.open(R/f'SceneryRuntime/TerrainColor/tiles/{x}_{y}.png')).astype(float)
    error=np.abs(expected-actual)
    assert error.max()<=1,(name,error.max())
    results.append(dict(name=name,key=[x,y],max_rgb_byte_error=float(error.max()),mean_rgb_byte_error=float(error.mean())))
out=R/'Saved/Validation/TerrainColor-20261217/geography.json'
out.write_text(json.dumps(dict(passed=True,reference='Independent rasterio/GDAL bounds-based bilinear resampling in linear light',cases=results),indent=2)+'\n')
print(json.dumps(results),flush=True)
