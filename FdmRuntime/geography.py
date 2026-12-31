"""Independent WGS84 Vincenty equations for the regional azimuthal-equidistant chart.
Heights are carried separately as explicit source orthometric meters; native datum is recorded per terrain tile.
"""
import math
A=6378137.;F=1/298.257223563;B=A*(1-F);LAT0=42.35105816666667;LON0=-71.01179388888889
def inverse(lat1,lon1,lat2,lon2):
 u1=math.atan((1-F)*math.tan(math.radians(lat1)));u2=math.atan((1-F)*math.tan(math.radians(lat2)));l=math.radians(lon2-lon1);q=l
 for i in range(64):
  sl,cl=math.sin(q),math.cos(q);p=math.cos(u2)*sl;t=math.cos(u1)*math.sin(u2)-math.sin(u1)*math.cos(u2)*cl;s=math.hypot(p,t)
  if s<1e-15:return 0.,0.
  c=math.sin(u1)*math.sin(u2)+math.cos(u1)*math.cos(u2)*cl;sig=math.atan2(s,c);sa=math.cos(u1)*math.cos(u2)*sl/s;ca=1-sa*sa;cm=c-2*math.sin(u1)*math.sin(u2)/ca if ca>1e-15 else 0.;k=F/16*ca*(4+F*(4-3*ca));old=q;q=l+(1-k)*F*sa*(sig+k*s*(cm+k*c*(-1+2*cm*cm)))
  if abs(q-old)<1e-13:break
 else:raise ValueError('WGS84 inverse failed to converge')
 us=ca*(A*A-B*B)/(B*B);k1=1+us/16384*(4096+us*(-768+us*(320-175*us)));k2=us/1024*(256+us*(-128+us*(74-47*us)));delta=k2*s*(cm+k2/4*(c*(-1+2*cm*cm)-k2/6*cm*(-3+4*s*s)*(-3+4*cm*cm)))
 return B*k1*(sig-delta),math.atan2(math.cos(u2)*math.sin(q),math.cos(u1)*math.sin(u2)-math.sin(u1)*math.cos(u2)*math.cos(q))
def direct(lat,lon,d,bearing):
 if not all(map(math.isfinite,(lat,lon,d,bearing))) or not 0<=d<=3000000:raise ValueError('Invalid regional coordinate')
 u=math.atan((1-F)*math.tan(math.radians(lat)));s1=math.atan2(math.tan(u),math.cos(bearing));sa=math.cos(u)*math.sin(bearing);ca=1-sa*sa;us=ca*(A*A-B*B)/(B*B);k1=1+us/16384*(4096+us*(-768+us*(320-175*us)));k2=us/1024*(256+us*(-128+us*(74-47*us)));s=d/(B*k1)
 for i in range(64):
  cm=math.cos(2*s1+s);ss,cs=math.sin(s),math.cos(s);delta=k2*ss*(cm+k2/4*(cs*(-1+2*cm*cm)-k2/6*cm*(-3+4*ss*ss)*(-3+4*cm*cm)));n=d/(B*k1)+delta
  if abs(n-s)<1e-13:s=n;break
  s=n
 else:raise ValueError('WGS84 direct failed to converge')
 ss,cs=math.sin(s),math.cos(s);t=math.sin(u)*ss-math.cos(u)*cs*math.cos(bearing);p=math.atan2(math.sin(u)*cs+math.cos(u)*ss*math.cos(bearing),(1-F)*math.hypot(sa,t));l=math.atan2(ss*math.sin(bearing),math.cos(u)*cs-math.sin(u)*ss*math.cos(bearing));k=F/16*ca*(4+F*(4-3*ca));return math.degrees(p),lon+math.degrees(l-(1-k)*F*sa*(s+k*ss*(cm+k*cs*(-1+2*cm*cm))))
def project(lat,lon):
 d,t=inverse(LAT0,LON0,lat,lon);return d*math.sin(t),d*math.cos(t)-800
def unproject(e,n):return direct(LAT0,LON0,math.hypot(e,n+800),math.atan2(e,n+800))
def frame(lat,lon):
 e,n=project(lat,lon);la,lo=direct(lat,lon,1,0);en,nn=project(la,lo);la,lo=direct(lat,lon,1,math.pi/2);ee,ne=project(la,lo);return (en-e,nn-n),(ee-e,ne-n)
