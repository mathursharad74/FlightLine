from pathlib import Path
p=Path(__file__).resolve().parents[1]/'Tools/prepare_city_ground_visuals.py';s=p.read_text(encoding='utf-8').replace('import concurrent.futures as cf','import concurrent.futures as cf\nimport threading');s=s.replace('def load(i):','def load_cached(i):')
s=s.replace("lat=(reg['bbox'][1]+reg['bbox'][3])*.5;cos=math.cos(math.radians(lat))", "lat=(reg['bbox'][1]+reg['bbox'][3])*.5;cos=math.cos(math.radians(lat));road_wkb=[];road_widths=[]")
a=s.index('  g=shapely.from_wkb(r[\'geometry\']);width=');z=s.index(' return (bg,STRtree(bg)',a)
s=s[:a]+'''  width=widths.get(r['class'],7)
  for rule in r.get('width_rules') or []:
   v=rule.get('value')
   if isinstance(v,(int,float)) and 2<=v<=60:width=v;break
  road_wkb.append(r['geometry']);road_widths.append(width)
 if road_wkb:
  source_roads=shapely.from_wkb(road_wkb);scaled=shapely.transform(source_roads,lambda a:a*np.array([cos,1.]));buffered=shapely.buffer(scaled,np.asarray(road_widths)/2/111320,quad_segs=2);roads=list(shapely.transform(buffered,lambda a:a/np.array([cos,1.])))
''' +s[z:]
pos=s.index('prior_visuals=');s=s[:pos]+'''load_lock=threading.RLock()
def load(i):
 with load_lock:return load_cached(i)
''' +s[pos:];p.write_text(s,encoding='utf-8')
