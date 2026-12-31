"""Temporal water-ROI diagnostics and contact sheets, not artifact-free certification."""
from pathlib import Path
import sys,json
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'Tools/CityPython'))
import numpy as np
from PIL import Image,ImageDraw
O=R/'Saved/Validation/Water-20261218';folder=O/'Views'
j=json.loads((folder/'report.json').read_text(encoding='utf-8'));groups={}
for row in j['captures']:groups.setdefault(row['case'],[]).append(row)
results=[];sheet=Image.new('RGB',(1280,4*384),(10,10,10));draw=ImageDraw.Draw(sheet)
for index,(name,rows) in enumerate(groups.items()):
 frames=[]
 for row in rows:
  a=np.asarray(Image.open(folder/row['file']).convert('RGB'),dtype=np.float32);h,w=a.shape[:2];frames.append(a[int(h*.65):int(h*.95),int(w*.15):int(w*.85)])
 deltas=[np.abs(a-b) for a,b in zip(frames,frames[1:])]
 results.append(dict(case=name,animated=rows[0]['animated'],clock_span_seconds=rows[-1]['water_clock_seconds']-rows[0]['water_clock_seconds'],water_roi_mean_successive_rgb_byte_delta=float(np.mean([d.mean() for d in deltas])),fraction_rgb_delta_over16=float(np.mean([(d.max(axis=2)>16).mean() for d in deltas])),roi_mean_luma=float(np.mean(frames[0])),scope='Bottom30%center70%ROI; camera/shore/TSR effects can remain. Inspect frames; no universal flicker threshold.'))
 source=Image.open(folder/rows[0]['file']).convert('RGB').resize((640,360));x=index%2*640;y=index//2*384;sheet.paste(source,(x,y+24));draw.text((x+8,y+5),name,fill='white')
 if name in ('harbor-calm','harbor-windy'):
  contact=Image.new('RGB',(1600,2*285),(10,10,10));d=ImageDraw.Draw(contact)
  for k,row in enumerate(rows):
   im=Image.open(folder/row['file']).convert('RGB');crop=im.crop((440,470,840,730)).resize((400,260));x=k%4*400;y=k//4*285;contact.paste(crop,(x,y+25));d.text((x+5,y+5),f"t={row['water_clock_seconds']:.3f}",fill='white')
  contact.save(folder/(name+'-temporal.png'))
sheet.save(O/'water-contact-sheet.png')
(O/'temporal-metrics.json').write_text(json.dumps(dict(scope='Diagnostic water ROI statistics; captures tied to report build/assets. No motion-compensated/headset comfort guarantee.',cases=results),indent=2)+'\n',encoding='utf-8')
for row in results:print(json.dumps(row))
