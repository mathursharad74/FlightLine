"""Compare sampled shoreline contour error for binary versus area coverage."""
from pathlib import Path
import sys,json
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'Tools/CityPython'));import numpy as np
from PIL import Image
from rasterio.features import rasterize
from rasterio.transform import from_origin
from shapely.geometry import Polygon,mapping,box
from shapely.affinity import scale
from shore_distance_coverage import distance_coverage
# Smooth non-grid-aligned natural coast plus a separate genuine rectangular pier.
w=2400.;samples=np.linspace(0,w,6001);curve=1100+220*np.sin(samples/410)+55*np.sin(samples/137);g=Polygon([(0,w),(w,w),*list(zip(samples[::-1],curve[::-1]))]);g=g.union(box(1850,700,1910,1500))
def image(n,hi=None):
 z=hi or n;a=rasterize([(mapping(g),255)],out_shape=(z,z),transform=from_origin(0,w,w/z,w/z),fill=0,dtype='uint8');return np.asarray(Image.fromarray(a).resize((n,n),Image.Resampling.BOX)) if hi else a
# Measure linearly reconstructed33.3% shoreline crossings, excluding the true pier.
def error(a):
 n=len(a);xs=np.arange(100,1750,2.7);truth=1100+220*np.sin(xs/410)+55*np.sin(xs/137);ys=np.arange(n);out=[]
 for x,t in zip(xs,truth):
  u=x/w*n-.5;i=int(np.floor(u));f=u-i;col=a[:,i]*(1-f)+a[:,i+1]*f;cross=np.where((col[:-1]>=85)&(col[1:]<85))[0]
  k=min(cross,key=lambda k:abs((w-(k+.5)*w/n)-t));v=k+(col[k]-85)/(col[k]-col[k+1]);out.append(w-(v+.5)*w/n-t)
 return float(np.sqrt(np.mean(np.square(out))))
a=image(256);area=image(512,1024);metric_g=scale(g,xfact=1/111320,yfact=1/111320,origin=(0,0));b=distance_coverage(metric_g,area,0,0,512,span=w/111320);ea,eb=error(a),error(b);assert eb<ea*.5,(ea,eb)
# Genuine wide right-angle structures stay opaque; smoothing must not round away docks.
x,y=1880,850;assert b[int((w-y)/w*512),int(x/w*512)]>=250
j=dict(passed=True,binary_rms_m=ea,distance_field_rms_m=eb,ratio=eb/ea,rectangular_pier_retained=True,scope='Analytical curved-edge and real-corner fixture at scaled equivalent resolutions; actual packaged views separately required');p=R/'Saved/Validation/ShoreEdges-20261218/edge-fixture.json';p.write_text(json.dumps(j,indent=2),encoding='utf-8');print(json.dumps(j))
