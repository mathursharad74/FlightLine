"""Download credited public MassGIS vectors into compact offline Flightline tiles.

No map imagery scraping. Uses official ArcGIS feature queries, complete ID batches,
stable source IDs, an explicit historic simulator coordinate convention and hashes.
Run with portable Python: python Tools/prepare_ma_vectors.py [--roads] [--mask].
"""
import argparse, concurrent.futures, hashlib, io, json, math, time, urllib.request, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'SourceAssets/Massachusetts/vectors'
ROADS = 'https://services1.arcgis.com/hGdibHYSPO59RG1h/arcgis/rest/services/MassDOTRoads_gdb/FeatureServer/0'
MASK = 'https://services1.arcgis.com/hGdibHYSPO59RG1h/arcgis/rest/services/Massachusetts_Municipalities_Hosted/FeatureServer/0'
WATER = 'https://services1.arcgis.com/hGdibHYSPO59RG1h/arcgis/rest/services/Massachusetts_Water_Features/FeatureServer/8'
BRIDGES='https://gis.massdot.state.ma.us/arcgis/rest/services/Roads/BridgesArcs/FeatureServer/0'
ITEMS = {'roads':'b06138b158694703a97d038be9a89610','mask':'54538f2f92d04c34957e6c2d460d0e5a'}
ORIGIN = json.loads((ROOT.parent/'flightline/boston-data.json').read_text())['origin']
TILE = 10000
FIELDS = 'OBJECTID,STREETNAME,CLASS,RDTYPE,FACILITY,OPERATION,SPEED_LIM,NUM_LANES,OPP_LANES,ROUTE_DIRECTION,SURFACE_WD,STRUCT_CND,MGIS_TOWN'

def request(url, params=None, timeout=100, attempts=5):
    body=None
    if params is not None:
        encoded=urllib.parse.urlencode(dict(f='json', **params))
        if len(encoded)>1800: body=encoded.encode('ascii')
        else: url += '?' + encoded
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(url, data=body, timeout=timeout) as r: data=json.load(r)
            if 'error' in data: raise RuntimeError(data['error'])
            return data
        except Exception:
            if attempt==attempts-1: raise
            time.sleep(2**attempt)

def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value,separators=(',',':')), encoding='utf-8')

def xy(p):
    return [round((p[0]-ORIGIN['lon'])*82300,2),round((p[1]-ORIGIN['lat'])*111320-800,2)]

def simplify(points,tolerance=2):
    # Iterative Ramer-Douglas-Peucker avoids recursion overflow on coastlines.
    if len(points)<3: return points
    keep={0,len(points)-1}; stack=[(0,len(points)-1)]
    while stack:
        a,b=stack.pop(); x,y=points[a]; dx=points[b][0]-x; dy=points[b][1]-y; den=dx*dx+dy*dy
        maximum=0; index=None
        for j in range(a+1,b):
            px,py=points[j]; t=max(0,min(1,((px-x)*dx+(py-y)*dy)/den)) if den else 0
            dist=(px-x-t*dx)**2+(py-y-t*dy)**2
            if dist>maximum: maximum,index=dist,j
        if maximum>tolerance*tolerance:
            keep.add(index);stack.extend(((a,index),(index,b)))
    return [points[i] for i in sorted(keep)]

def features(url, fields, name):
    raw=OUT/'raw'/name; raw.mkdir(parents=True,exist_ok=True)
    ids=request(url+'/query',{'where':'1=1','returnIdsOnly':'true'})['objectIds']; ids.sort()
    batches=[ids[i:i+500] for i in range(0,len(ids),500)]
    def fetch(row):
        i,batch=row; p=raw/f'{i:05}.json'
        if p.exists(): value=json.loads(p.read_text())
        else:
            value=request(url+'/query',{'objectIds':','.join(map(str,batch)),'outFields':fields,'outSR':4326,'returnGeometry':'true'})
            write(p,value)
        got={f['attributes']['OBJECTID'] for f in value['features']}
        if got!=set(batch): raise RuntimeError(f'Incomplete {name} batch {i}: {len(got)}/{len(batch)}')
        return value['features']
    output=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for i,result in enumerate(pool.map(fetch,enumerate(batches))):
            output.extend(result)
            if i%20==0: print(name,len(output),'/',len(ids),flush=True)
    return output

def build_roads():
    records=features(ROADS,FIELDS,'roads'); tiles={}; excluded=0; vertex_count=0
    for f in records:
        a=f['attributes']; cls=a.get('CLASS') or a.get('RDTYPE') or 6
        # Never drive surface cars along tunnels, pedestrian facilities or double decks
        # with unknown height. A 2D line is not reliable bridge deck elevation.
        blocked=cls in (8,9,10,11) or a.get('FACILITY') in (3,4,11,12)
        for part,path in enumerate(f.get('geometry',{}).get('paths',[])):
            pts=simplify([xy(p) for p in path]); length=sum(math.dist(x,y) for x,y in zip(pts,pts[1:]))
            if len(pts)<2 or length<5: excluded+=1;continue
            speed=a.get('SPEED_LIM'); observed=bool(speed and 5<=speed<=80)
            speed=float(speed)*.44704 if observed else {1:26.8,2:20.1,3:17.9,4:13.4,5:8.9,6:8.9,7:11.2}.get(cls,8.9)
            row={'id':a['OBJECTID'],'part':part,'class':cls,'points':pts,'length_m':round(length,2),'operation':a.get('OPERATION'),'route_direction':a.get('ROUTE_DIRECTION'),'speed_mps':round(speed,3),'speed_source':'posted_mph' if observed else 'class_visual_assumption','lanes':a.get('NUM_LANES'),'opposite_lanes':a.get('OPP_LANES'),'facility':a.get('FACILITY'),'traffic_eligible':not blocked,'bridge_height_m':None,'name':a.get('STREETNAME') or ''}
            # Repeat into every overlapping tile; runtime must de-duplicate by id+part.
            xs=[p[0] for p in pts];ys=[p[1] for p in pts]
            for tx in range(math.floor(min(xs)/TILE),math.floor(max(xs)/TILE)+1):
                for ty in range(math.floor(min(ys)/TILE),math.floor(max(ys)/TILE)+1): tiles.setdefault((tx,ty),[]).append(row)
            vertex_count+=len(pts)
    for (tx,ty),rows in tiles.items(): write(OUT/'roads'/f'{tx}_{ty}.json',{'tile':[tx,ty],'roads':rows})
    index={'tile_size_m':TILE,'tiles':[{'tile':[x,y],'file':f'roads/{x}_{y}.json','roads':len(v)} for (x,y),v in sorted(tiles.items())],'source_features':len(records),'vertices':vertex_count,'excluded_degenerate_parts':excluded}
    write(OUT/'roads-index.json',index);return index

def build_mask():
    records=features(MASK,'OBJECTID,TOWN,TOWN_ID,TYPE','mask')
    rows=[{'id':f['attributes']['OBJECTID'],'town':f['attributes']['TOWN'],'type':f['attributes'].get('TYPE'),'rings':[simplify([xy(p) for p in r],5) for r in f['geometry']['rings']]} for f in records]
    write(OUT/'municipal-land-mask.json',{'municipalities':rows,'coast':'generalized, not tidal/survey precise','ring_rule':'even-odd per municipality, then union'});return len(rows)

def build_water():
    records=features(WATER,'OBJECTID,NAME,POLY_CODE,SOURCE,RESOLUTION','water');tiles={}
    for f in records:
        if not f.get('geometry'):continue
        rings=[simplify([xy(p) for p in r],3) for r in f['geometry']['rings']]
        row={'id':f['attributes']['OBJECTID'],'name':f['attributes'].get('NAME'),'polygon_code':f['attributes'].get('POLY_CODE'),'rings':rings}
        pts=[p for r in rings for p in r]
        if not pts: continue
        for tx in range(math.floor(min(p[0] for p in pts)/TILE),math.floor(max(p[0] for p in pts)/TILE)+1):
            for ty in range(math.floor(min(p[1] for p in pts)/TILE),math.floor(max(p[1] for p in pts)/TILE)+1): tiles.setdefault((tx,ty),[]).append(row)
    for (tx,ty),rows in tiles.items():write(OUT/'water'/f'{tx}_{ty}.json',{'tile':[tx,ty],'water':rows})
    index={'tile_size_m':TILE,'source_features':len(records),'source':WATER,'tiles':[{'tile':[x,y],'file':f'water/{x}_{y}.json'} for x,y in sorted(tiles)],'limits':'1:25,000 mapped hydrography; 3m simplification does not imply 3m source accuracy. Includes coast/ocean polygons according to POLY_CODE; use even-odd rings.'}
    write(OUT/'water-index.json',index);return len(records)

def build_bridges():
    records=features(BRIDGES,'OBJECTID,BIN,BridgeName,FacilityCarried,FeatureIntersected','bridges')
    rows=[{'id':f['attributes']['OBJECTID'],'bin':f['attributes'].get('BIN'),'name':f['attributes'].get('BridgeName'),'paths':[[xy(p) for p in r] for r in f.get('geometry',{}).get('paths',[])],'deck_height_m':None} for f in records]
    write(OUT/'bridge-exclusions.json',{'source':BRIDGES,'bridges':rows,'policy':'Exclude nearby animated surface traffic until verified bridge deck elevations are implemented. These 2D bridge centerlines are not deck meshes or deck heights.'});return len(rows)

def vet_traffic():
    bridges=json.loads((OUT/'bridge-exclusions.json').read_text())['bridges'];grid={};margin=25
    for bridge in bridges:
        for path in bridge['paths']:
            for a,b in zip(path,path[1:]):
                for gx in range(math.floor((min(a[0],b[0])-margin)/100),math.floor((max(a[0],b[0])+margin)/100)+1):
                    for gy in range(math.floor((min(a[1],b[1])-margin)/100),math.floor((max(a[1],b[1])+margin)/100)+1):grid.setdefault((gx,gy),[]).append((a,b))
    def point_segment(p,a,b):
        dx=b[0]-a[0];dy=b[1]-a[1];den=dx*dx+dy*dy
        t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/den)) if den else 0
        return (p[0]-a[0]-t*dx)**2+(p[1]-a[1]-t*dy)**2
    def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    def near_bridge(points):
        for a,b in zip(points,points[1:]):
            for gx in range(math.floor(min(a[0],b[0])/100),math.floor(max(a[0],b[0])/100)+1):
                for gy in range(math.floor(min(a[1],b[1])/100),math.floor(max(a[1],b[1])/100)+1):
                    for c,d in grid.get((gx,gy),[]):
                        if max(a[0],b[0])+margin<min(c[0],d[0]) or max(c[0],d[0])+margin<min(a[0],b[0]) or max(a[1],b[1])+margin<min(c[1],d[1]) or max(c[1],d[1])+margin<min(a[1],b[1]):continue
                        if cross(a,b,c)*cross(a,b,d)<0 and cross(c,d,a)*cross(c,d,b)<0:return True
                        if min(point_segment(a,c,d),point_segment(b,c,d),point_segment(c,a,b),point_segment(d,a,b))<=margin*margin:return True
        return False
    index=json.loads((OUT/'roads-index.json').read_text());cache={};counts={}
    for tile in index['tiles']:
        path=OUT/tile['file'];value=json.loads(path.read_text())
        for road in value['roads']:
            key=(road['id'],road['part'])
            if key not in cache:
                reasons=[]
                if road['class'] in (8,9,10,11) or road['facility'] in (3,4,11,12):reasons.append('tunnel_pedestrian_or_doubledeck')
                if road['operation']!=2:reasons.append('unknown_or_unverified_oneway_direction')
                if near_bridge(road['points']):reasons.append('within25m_of_unresolved_bridge_centerline')
                cache[key]=reasons
                for reason in reasons:counts[reason]=counts.get(reason,0)+1
            road['traffic_exclusions']=cache[key];road['traffic_eligible']=not cache[key]
        write(path,value)
    report={'unique_road_parts':len(cache),'eligible':sum(not r for r in cache.values()),'exclusion_counts':counts,'bridge_buffer_m':margin,'policy':'Conservative 2D bridge proximity, not verified deck geometry. No animation on unverified one-way digitization.'}
    write(OUT/'traffic-eligibility.json',report);print(report,flush=True);return report

def build_landcover():
    from PIL import Image
    import numpy as np
    service='https://arcgisserver.digital.mass.gov/arcgisserver/rest/services/AGOL/LandCoverLandUse2016/MapServer'
    classfile=OUT/'landcover-classes.json'
    if classfile.exists(): classes=json.loads(classfile.read_text())
    else:
        def lookup(code):
            r=request(service+'/0/query',{'where':f'COVERCODE={code}','outFields':'COVERCODE,COVERNAME','returnGeometry':'false','resultRecordCount':1})
            return r['features'][0]['attributes'] if r['features'] else None
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool: classes=[x for x in pool.map(lookup,range(1,26)) if x]
        write(classfile,classes)
    def encoded_color(code):return [code*8,(code*37)%251,(code*73)%251,255]
    infos=[{'value':str(c['COVERCODE']),'label':c['COVERNAME'],'symbol':{'type':'esriSFS','style':'esriSFSSolid','color':encoded_color(c['COVERCODE']),'outline':None}} for c in classes]
    dynamic=[{'id':0,'source':{'type':'mapLayer','mapLayerId':0},'drawingInfo':{'renderer':{'type':'uniqueValue','field1':'COVERCODE','fieldDelimiter':',','defaultSymbol':{'type':'esriSFS','style':'esriSFSSolid','color':[0,0,0,0],'outline':None},'uniqueValueInfos':infos},'transparency':0},'minScale':0,'maxScale':0}]
    index=json.loads((OUT/'roads-index.json').read_text());tile_set={tuple(t['tile']) for t in index['tiles']}
    for town in json.loads((OUT/'municipal-land-mask.json').read_text())['municipalities']:
        # Per ring bounds retains roadless coastal islands without the huge sea
        # envelope between distant multipart town polygons.
        for ring in town['rings']:
            for tx in range(math.floor(min(p[0] for p in ring)/TILE),math.floor(max(p[0] for p in ring)/TILE)+1):
                for ty in range(math.floor(min(p[1] for p in ring)/TILE),math.floor(max(p[1] for p in ring)/TILE)+1):tile_set.add((tx,ty))
    tiles=[list(t) for t in sorted(tile_set,key=lambda t:math.hypot(t[0],t[1]))]
    def export(tile):
        tx,ty=tile; out=OUT/'landcover'/f'{tx}_{ty}.lc8'; png=out.with_suffix('.png')
        georef=out.with_suffix('.metadata.json')
        if out.exists() and out.stat().st_size==512*512 and georef.exists():
            saved=json.loads(georef.read_text())
            if saved.get('encoding_version')==2:return saved
        west=tx*TILE/82300+ORIGIN['lon'];east=(tx+1)*TILE/82300+ORIGIN['lon']
        south=(ty*TILE+800)/111320+ORIGIN['lat'];north=((ty+1)*TILE+800)/111320+ORIGIN['lat']
        params={'bbox':f'{west},{south},{east},{north}','bboxSR':4326,'imageSR':4326,'size':'512,512','format':'png32','transparent':'true','dpi':96,'dynamicLayers':json.dumps(dynamic,separators=(',',':'))}
        # A 1x1 metadata export has the identical square aspect ratio and extent
        # as 512x512, without needlessly drawing the full categorical image twice.
        result=request(service+'/export',dict(params,size='1,1'),timeout=60,attempts=2)
        # Published service's href points at a broken REST directory route.
        # Use its documented f=image export, with identical parameters, instead.
        body=urllib.parse.urlencode(dict(f='image',**params)).encode('ascii')
        for attempt in range(3):
            try:
                with urllib.request.urlopen(urllib.request.Request(service+'/export',data=body,headers={'Content-Type':'application/x-www-form-urlencoded'}),timeout=100) as r:raw=r.read()
                break
            except Exception:
                if attempt==2:raise
                time.sleep(5*(attempt+1))
        array=np.array(Image.open(io.BytesIO(raw)).convert('RGBA'))
        # Exact color only; anti-aliased boundaries remain unknown, never guessed forest.
        values=np.zeros(array.shape[:2],dtype=np.uint8)
        for c in classes:
            color=encoded_color(c['COVERCODE'])
            exact=np.all(array==np.array(color,dtype=np.uint8),axis=2)
            values[exact]=c['COVERCODE']
        # MapServer expands bbox to image aspect ratio. Nearest resample using its
        # returned georeference, never assume its pixels match our tile extent.
        ex=result.get('extent',{});actual=tuple(ex.get(k) for k in ('xmin','ymin','xmax','ymax'))
        if any(a is None for a in actual):raise RuntimeError('Missing export extent')
        aw,ass,ae,an=actual
        if aw>west+1e-7 or ae<east-1e-7 or ass>south+1e-7 or an<north-1e-7:raise RuntimeError('Export does not cover complete requested tile')
        cols=np.floor(((west+(np.arange(512)+.5)*(east-west)/512)-aw)/(ae-aw)*array.shape[1]).astype(int)
        rows=np.floor((an-(north-(np.arange(512)+.5)*(north-south)/512))/(an-ass)*array.shape[0]).astype(int)
        values=values[np.ix_(np.clip(rows,0,array.shape[0]-1),np.clip(cols,0,array.shape[1]-1))]
        out.parent.mkdir(parents=True,exist_ok=True);png.write_bytes(raw);out.write_bytes(values.tobytes())
        metadata={'tile':tile,'file':f'landcover/{tx}_{ty}.lc8','bytes':512*512,'classified_pixels':int(np.count_nonzero(values)),'raw_export_extent':actual,'encoding_version':2}
        write(georef,metadata);return metadata
    output=[];failures=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        futures={pool.submit(export,t):t for t in tiles}
        for future in concurrent.futures.as_completed(futures):
            try:output.append(future.result())
            except Exception as e:failures.append({'tile':futures[future],'error':str(e)})
            print('landcover',len(output),'/',len(tiles),'failed',len(failures),flush=True)
            write(OUT/'landcover-index.json',{'tile_size_m':TILE,'width':512,'height':512,'row_order':'north to south; row0 at north edge; cell centers','encoding':'uint8 COVERCODE, 0 unknown; exact dynamic renderer colors only','source':service,'classes':classes,'tiles':sorted(output,key=lambda r:r['tile']),'failures':failures,'limits':'2016 source; approximately19.5m raster export is not survey resolution. Unknown/boundary cells must exclude vegetation. Independent building/runway/road/water exclusions required.'})
    return len(output)

def main():
    p=argparse.ArgumentParser();p.add_argument('--roads',action='store_true');p.add_argument('--mask',action='store_true');p.add_argument('--water',action='store_true');p.add_argument('--bridges',action='store_true');p.add_argument('--landcover',action='store_true');p.add_argument('--vet',action='store_true');args=p.parse_args()
    OUT.mkdir(parents=True,exist_ok=True);summary={}
    defaults=not(args.roads or args.mask or args.water or args.bridges or args.landcover or args.vet)
    if args.roads or defaults: summary['roads']=build_roads()
    if args.mask or defaults: summary['municipalities']=build_mask()
    if args.water: summary['water_polygons']=build_water()
    if args.bridges: summary['bridges']=build_bridges()
    if args.landcover: summary['landcover_tiles']=build_landcover()
    if args.vet or ((args.roads or defaults or args.bridges) and (OUT/'roads-index.json').exists() and (OUT/'bridge-exclusions.json').exists()):summary['traffic']=vet_traffic()
    # Preserve completed independent preparations in the final summary.
    if (OUT/'roads-index.json').exists():summary['roads']=json.loads((OUT/'roads-index.json').read_text())
    if (OUT/'municipal-land-mask.json').exists():summary['municipalities']=len(json.loads((OUT/'municipal-land-mask.json').read_text())['municipalities'])
    if (OUT/'water-index.json').exists():summary['water_polygons']=json.loads((OUT/'water-index.json').read_text())['source_features']
    if (OUT/'bridge-exclusions.json').exists():summary['bridges']=len(json.loads((OUT/'bridge-exclusions.json').read_text())['bridges'])
    metadata={name:request(f'https://www.arcgis.com/sharing/rest/content/items/{item}',{}) for name,item in ITEMS.items()}
    write(OUT/'source-metadata.json',metadata)
    manifest={'origin':ORIGIN,'coordinates':{'x':'east meters = (lon-origin.lon)*82300','y':'north meters = (lat-origin.lat)*111320-800','inverse':'lon=x/82300+origin.lon; lat=(y+800)/111320+origin.lat','z':'none; runtime samples source-backed terrain; bridge/tunnel vertical placement unresolved','warning':'Historic simulator equirectangular convention; metric scale distortion grows away from Boston. Not EPSG26986 or survey coordinates.'},'credit':'MassGIS (Bureau of Geographic Information), Commonwealth of Massachusetts EOTSS; Massachusetts Department of Transportation','sources':{'roads':ROADS,'mask':MASK,'water':WATER,'bridges':BRIDGES},'summary':summary,'traffic_limits':'Animation routes, not live traffic. OPERATION identifies one/two way, not digitized direction. ROUTE_DIRECTION is route designation, not guaranteed travel alignment. No safe bridge deck heights. Runtime must avoid unresolved elevated spans and keep lane policy explicit.','vegetation_limits':'Municipal coast mask excludes ocean; inland water, buildings, runway and landcover masks required separately. Do not claim these files alone provide safe vegetation placement.','files':[]}
    for path in sorted(OUT.rglob('*')):
        if not path.is_file() or path.suffix not in ('.json','.lc8','.png') or 'raw' in path.parts or path.name=='manifest.json':continue
        manifest['files'].append({'file':path.relative_to(OUT).as_posix(),'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    write(OUT/'manifest.json',manifest);print(json.dumps({'roads':summary.get('roads',{}).get('source_features'),'municipalities':summary.get('municipalities'),'tiles':len(summary.get('roads',{}).get('tiles',[]))}),flush=True)

if __name__=='__main__': main()
