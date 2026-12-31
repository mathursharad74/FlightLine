"""Local runway temporal measurements, with approximate planar motion compensation.

Residuals are diagnostic comparisons, not automatic proof of artifact absence.
"""
from pathlib import Path
import sys,json
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'Tools/CityPython'))
import numpy as np
from PIL import Image,ImageDraw
root=R/'Saved/Validation/RunwayVisualQA-20261217'/sys.argv[1]
results=[]
for folder in sorted(root.iterdir()):
 if not (folder/'report.json').exists():continue
 report=json.loads((folder/'report.json').read_text());captures=report['captures'];assert report['passed_capture_integrity']
 stats=[]
 for group in range(6):
  rows=[x for x in captures if x['group']==group];images=[np.asarray(Image.open(folder/x['file']).convert('RGB'),dtype=float) for x in rows]
  if len(images)!=8:continue
  h,w=images[0].shape[:2];y,x=np.mgrid[430:min(h-20,620),500:min(w-20,1420)];x=x.astype(float);y=y.astype(float)
  raw=[];warped=[];large=[]
  for a,b,im1,im2 in zip(rows,rows[1:],images,images[1:]):
   raw.append(float(np.abs(im1[y.astype(int),x.astype(int)]-im2[y.astype(int),x.astype(int)]).mean()))
   if 'camera_cm' not in a or 'runway_ground_cm' not in a:continue
   f=w/(2*np.tan(np.deg2rad(a['horizontal_fov'])/2));c=np.array(a['camera_cm']);c2=np.array(b['camera_cm'])
   ray=np.array(a['camera_forward'])+((x-w/2)/f)[...,None]*a['camera_right']-((y-h/2)/f)[...,None]*a['camera_up']
   t=(a['runway_ground_cm']-c[2])/ray[...,2];world=c+ray*t[...,None];d=world-c2;depth=d@np.array(b['camera_forward'])
   xx=w/2+f*(d@np.array(b['camera_right']))/depth;yy=h/2-f*(d@np.array(b['camera_up']))/depth
   valid=(xx>=0)&(xx<w-1)&(yy>=0)&(yy<h-1)&(depth>100)&(t>0)&(t<15000)
   ix=np.clip(np.floor(xx).astype(int),0,w-2);iy=np.clip(np.floor(yy).astype(int),0,h-2);u=(xx-ix)[...,None];v=(yy-iy)[...,None]
   aligned=(im2[iy,ix]*(1-u)+im2[iy,ix+1]*u)*(1-v)+(im2[iy+1,ix]*(1-u)+im2[iy+1,ix+1]*u)*v
   delta=np.abs(im1[y.astype(int),x.astype(int)]-aligned)
   if valid.any():warped.append(float(delta[valid].mean()));large.append(float((delta[valid].max(axis=1)>16).mean()))
  stats.append({'group':group,'speed_range_knots':[rows[0]['ias_knots'],rows[-1]['ias_knots']],'raw_mean_rgb_delta':float(np.mean(raw)),'planar_compensated_mean_rgb_delta':float(np.mean(warped)) if warped else None,'compensated_gt16_fraction':float(np.mean(large)) if large else None})
  if group in (0,3):
   sheet=Image.new('RGB',(4*600,2*280),(20,20,20));draw=ImageDraw.Draw(sheet)
   for i,row in enumerate(rows):
    source=Image.open(folder/row['file']).convert('RGB');crop=source.crop((660,650,1260,900));px=i%4*600;py=i//4*280;sheet.paste(crop,(px,py+30));draw.text((px+5,py+5),f"{row['file']}  {row['ias_knots']:.1f}kt",fill='white')
   sheet.save(folder/f'group-{group}-contact.png')
 results.append({'case':folder.name,'groups':stats})
out={'scope':'Fixed runwayROI; raw paused differences and approximate flat-plane camera-motion compensation. Perspective/terrain/occlusion errors remain; visually inspect frames. Byte deltas are not an absolute comfort metric.','cases':results}
(root/'temporal-metrics.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
for case in results:print(case['case'],json.dumps(case['groups'][0]))
