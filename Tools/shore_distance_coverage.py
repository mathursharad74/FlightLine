"""Stable shoreline distance coverage from unchanged vectors; existing85/255 clip is zero distance."""
import numpy as np,shapely
from shapely.strtree import STRtree
from PIL import Image,ImageFilter

def distance_coverage(g,area,x,y,n=2048,span=.125):
 # A narrow band around the mapped contour, not a polygon smoothing operation.
 binary=Image.fromarray(np.where(area>=128,255,0).astype('uint8'));lo=np.asarray(binary.filter(ImageFilter.MinFilter(13)));hi=np.asarray(binary.filter(ImageFilter.MaxFilter(13)));rows,cols=np.nonzero(lo!=hi)
 out=area.copy() # Keep subpixel isolated source coverage when no signed-distance band is representable.
 if not len(rows):return out
 cos=np.cos(np.radians(y+span*.5));scale=np.array([111320*cos,111320.]);segments=[]
 for line in shapely.get_parts(g.boundary):
  c=shapely.get_coordinates(line)*scale
  if len(c)>1:segments.extend(shapely.linestrings(np.stack([c[:-1],c[1:]],axis=1)))
 tree=STRtree(segments);lon=x+(cols+.5)*span/n;lat=y+span-(rows+.5)*span/n;points=shapely.points(lon*scale[0],lat*scale[1]);index,d=tree.query_nearest(points,return_distance=True,all_matches=False);ordered=np.zeros(len(points));ordered[index[0]]=d
 shapely.prepare(g);inside=shapely.contains_xy(g,lon,lat);signed=np.where(inside,ordered,-ordered);radius=4*111320*span/n;out[rows,cols]=np.clip(np.rint(85+signed*(170/radius)),0,255).astype('uint8');return out
