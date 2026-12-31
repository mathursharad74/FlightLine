"""Build geographic, centimeter Z-up OBJ meshes; no engine required.

Courtyard roofs require numpy and mapbox-earcut (BSD/ISC licensed). Install with
python -m pip install numpy mapbox-earcut. Optional local Tools/dependencies is
also supported; these are asset build dependencies, not game dependencies.
"""
import json, math, hashlib, struct, zlib, argparse, sys
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'SourceAssets' / 'DerivedGeometry'
sys.path.insert(0, str(Path(__file__).resolve().parent / 'dependencies'))

def clean_ring(ring, clockwise=False):
    p=[]
    for v in ring:
        v=tuple(v[:2])
        if not p or v!=p[-1]: p.append(v)
    if p and p[-1]==p[0]:p.pop()
    area=sum(p[i][0]*p[(i+1)%len(p)][1]-p[(i+1)%len(p)][0]*p[i][1] for i in range(len(p)))
    if (area<0)!=clockwise:p.reverse()
    return p

def inside_ring(e,n,p):
    inside=False
    for j,a in enumerate(p):
        z=p[(j+1)%len(p)]
        if (a[1]>n)!=(z[1]>n) and e<(z[0]-a[0])*(n-a[1])/(z[1]-a[1])+a[0]:inside=not inside
    return inside

def inside_building(e,n,outer,holes):
    return inside_ring(e,n,outer) and not any(inside_ring(e,n,h) for h in holes)

def ring_area(p):
    if not p:return 0
    origin=p[0]
    return abs(sum(cross(origin,p[i],p[(i+1)%len(p)]) for i in range(len(p)))/2)

def triangulate_building(outer,holes=()):
    outer=clean_ring(outer); holes=[clean_ring(h,clockwise=True) for h in holes]
    if len(outer)<3 or any(len(h)<3 for h in holes):return outer,[],[]
    try:
        import numpy as np
        import mapbox_earcut
    except ImportError as exc:
        if not holes:
            p,ts=triangulate(outer)
            return p,ts,[outer]
        raise RuntimeError('Courtyard geometry requires numpy and mapbox-earcut; install these asset build dependencies. Refusing to fill courtyard holes.') from exc
    rings=[outer]+holes; vertices=[v for r in rings for v in r]
    ends=[]; total=0
    for r in rings:total+=len(r);ends.append(total)
    indices=mapbox_earcut.triangulate_float64(np.asarray(vertices,dtype=np.float64),np.asarray(ends,dtype=np.uint32))
    ts=[]
    for i in range(0,len(indices),3):
        a,b,c=map(int,indices[i:i+3])
        if abs(cross(vertices[a],vertices[b],vertices[c]))<1e-8:continue
        if cross(vertices[a],vertices[b],vertices[c])<0:b,c=c,b
        ts.append((a,b,c))
    expected=ring_area(outer)-sum(ring_area(r) for r in holes)
    actual=sum(cross(vertices[a],vertices[b],vertices[c])/2 for a,b,c in ts)
    if expected<=0 or abs(actual-expected)>max(.001,expected*1e-7):
        # Invalid/touching rings must never silently become filled courtyard roofs.
        return vertices,[],rings
    return vertices,ts,rings

def cross(a,b,c): return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def triangulate(poly):
    # Ear clipping supports the concave municipal building footprints.
    p = list(poly)
    if sum(p[i][0]*p[(i+1)%len(p)][1]-p[(i+1)%len(p)][0]*p[i][1] for i in range(len(p))) < 0: p.reverse()
    ids=list(range(len(p))); triangles=[]
    while len(ids)>3:
        found=False
        for k,b in enumerate(ids):
            a,c=ids[k-1],ids[(k+1)%len(ids)]
            if cross(p[a],p[b],p[c])<=1e-7: continue
            if any(cross(p[a],p[b],p[t])>=-1e-7 and cross(p[b],p[c],p[t])>=-1e-7 and cross(p[c],p[a],p[t])>=-1e-7 for t in ids if t not in (a,b,c)): continue
            triangles.append((a,b,c)); ids.pop(k); found=True; break
        if not found: return p, []
    if len(ids)==3: triangles.append(tuple(ids))
    return p,triangles

class Mesh:
    def __init__(self): self.v=[];self.uv=[];self.f=[]
    def tri(self, pts, uv=None):
        n=len(self.v)+1
        self.v.extend(pts); self.uv.extend(uv or [(0,0),(1,0),(1,1)])
        self.f.append((n,n+1,n+2))
    def quad(self,p,uv=None):
        uv=uv or [(0,0),(1,0),(1,1),(0,1)]
        self.tri([p[i] for i in (0,1,2)],[uv[i] for i in (0,1,2)])
        self.tri([p[i] for i in (0,2,3)],[uv[i] for i in (0,2,3)])
    def box(self,e,n,h,se,sn,sh):
        v=[xyz(e+se*a/2,n+sn*b/2,h+sh*c/2) for a,b,c in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
        for q in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:self.quad([v[i] for i in q])
    def tube(self,e,n,h,r,length):
        for i in range(16):
            a=i*math.tau/16;b=(i+1)*math.tau/16
            self.quad([xyz(e+math.cos(a)*r,n-length/2,h+math.sin(a)*r),xyz(e+math.cos(b)*r,n-length/2,h+math.sin(b)*r),xyz(e+math.cos(b)*r,n+length/2,h+math.sin(b)*r),xyz(e+math.cos(a)*r,n+length/2,h+math.sin(a)*r)])
    def save(self,name,material,rows):
        path=OUT/(name+'.obj')
        with path.open('w') as f:
            f.write('# Flightline UE: X north, Y east, Z up; centimeters\no '+name+'\n')
            for v in self.v: f.write('v %.4f %.4f %.4f\n'%tuple(v))
            for u in self.uv: f.write('vt %.8f %.8f\n'%tuple(u))
            for t in self.f: f.write('f '+' '.join('%d/%d'%(i,i) for i in t)+'\n')
        rows.append(dict(name=name,file=path.name,material=material,triangles=len(self.f),sha256=hashlib.sha256(path.read_bytes()).hexdigest()))

def xyz(e,n,h):
    # Legacy FBX/OBJ importer ConvertPos unconditionally flips Y (verified UE5.8
    # FbxUtilsImport.cpp). Disable scene axis conversion and compensate here.
    return (n*100,-e*100,h*100)
def facade(name,base):
    size=512;rows=[]
    for y in range(size):
        row=bytearray()
        for x in range(size):
            c=base
            if 100<x<412 and 55<y<405:
                c=(66,83,92) if x%156<5 else (35+int(y/30),63+int(y/30),80+int(y/30))
            elif 95<x<417 and 50<y<410:c=(110,111,106)
            elif name=='Brick' and (y%24<2 or (x+(12 if (y//24)%2 else 0))%48<2):c=(89,70,57)
            elif name=='Glass' and (x<6 or y<6):c=(70,78,79)
            row.extend(c)
        rows.append(b'\0'+bytes(row))
    def chunk(k,b):return struct.pack('>I',len(b))+k+b+struct.pack('>I',zlib.crc32(k+b)&0xffffffff)
    png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',size,size,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(rows)))+chunk(b'IEND',b'')
    (OUT/('Facade_'+name+'.png')).write_bytes(png)
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--buildings',type=Path,help='Explicit building source; defaults to buildings-corrected.json when present')
    args=parser.parse_args()
    corrected=ROOT/'SourceAssets/buildings-corrected.json'
    building_source=args.buildings or (corrected if corrected.exists() else ROOT/'SourceAssets/buildings.json')
    OUT.mkdir(parents=True,exist_ok=True);rows=[];chunks=defaultdict(Mesh);skipped=[];count=0;accepted=[];roof_source_area=0;roof_generated_area=0;generated_holes=0
    for name,base in [('Glass',(79,103,115)),('Brick',(105,67,48)),('Stone',(157,156,143))]:facade(name,base)
    data=json.loads(building_source.read_text())
    for b in data:
        p,ts,rings=triangulate_building(b['points'],b.get('holes',[]))
        if not ts:skipped.append(b['id']);continue
        h=float(b['height']);e=sum(v[0] for v in p)/len(p);n=sum(v[1] for v in p)/len(p)
        prefix='City_%s_%s'%(str(math.floor(e/600)).replace('-','m'),str(math.floor(n/600)).replace('-','m'))
        kind='Glass' if h>65 else ('Brick' if int(b['id'])%3==0 else 'Stone')
        wall=chunks[(prefix,kind)];roof=chunks[(prefix,'Roof')]
        for ring in rings:
            for i,a in enumerate(ring):
                z=ring[(i+1)%len(ring)];length=math.dist(a,z)
                wall.quad([xyz(*a,0),xyz(*z,0),xyz(*z,h),xyz(*a,h)],[(0,0),(length/6,0),(length/6,h/4),(0,h/4)])
        for t in ts: roof.tri([xyz(*p[i],h) for i in t],[(p[i][0]/5,p[i][1]/5) for i in t])
        count+=1;accepted.append(b)
        roof_source_area+=ring_area(rings[0])-sum(ring_area(r) for r in rings[1:])
        roof_generated_area+=sum(abs(cross(p[a],p[z],p[c]))/2 for a,z,c in ts)
        generated_holes+=len(rings)-1
    for (prefix,kind),m in chunks.items():m.save(prefix+'_'+kind,kind,rows)
    aerial=json.loads((ROOT/'SourceAssets/aerial.json').read_text())
    for tile in aerial:
        m=Mesh();x0,n0=tile['northwest'];x1,n1=tile['southeast']
        for p in tile['pieces']:
            pts=[(p['x0'],p['z0']),(p['x1'],p['z0']),(p['x1'],p['z1']),(p['x0'],p['z1'])]
            # OBJ V is bottom-up; photographic north must appear at image top.
            m.quad([xyz(*v,0) for v in pts],[((v[0]-x0)/(x1-x0),1-(n0-v[1])/(n0-n1)) for v in pts])
        name=Path(tile['file']).stem;m.save('Aerial_'+name,'Aerial:'+name,rows)
    runways=[((0,-800),(1029,2077),46),((-209,-29),(599,2232),46),((-91,-277),(1983,219),46),((-945,-183),(292,-1074),30),((262,1664),(811,1110),30),((-502,1784),(1663,-400),46)]
    marks=Mesh()
    for i,(a,b,width) in enumerate(runways):
        length=math.dist(a,b);d=((b[0]-a[0])/length,(b[1]-a[1])/length);r=(-d[1],d[0]);m=Mesh()
        def rect(center,w,l,height):
            return [xyz(center[0]+r[0]*w*s+d[0]*l*t,center[1]+r[1]*w*s+d[1]*l*t,height) for s,t in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]]
        center=((a[0]+b[0])/2,(a[1]+b[1])/2)
        m.quad(rect(center,width,length,.06+i*.002),[(0,0),(width/5,0),(width/5,length/5),(0,length/5)])
        m.save('Runway_%d'%i,'Asphalt',rows)
        for j in range(int(length/60)):
            c=(a[0]+d[0]*(40+j*60),a[1]+d[1]*(40+j*60));marks.quad(rect(c,.9,25,.10+i*.002))
    marks.save('Runway_Markings','White',rows)
    props={k:Mesh() for k in ['Metal','White','Blue','Dark']};hvac=0
    for b in accepted:
        if b['height']<12 or hvac>=2600:continue
        p=b['points'];e=sum(v[0] for v in p)/len(p);n=sum(v[1] for v in p)/len(p)
        # Exclude concave-footprint centroids outside their actual roofs.
        inside=inside_building(e,n,p,b.get('holes',[]))
        if inside:props['Metal'].box(e,n,b['height']+.75,3,2,1.5);hvac+=1
    for i in range(22):
        e=-900+(i%11)*42;n=450+(i//11)*500;h=3.4
        props['White'].tube(e,n,h,1.5,30)
        props['Metal'].box(e,n-1,h-.25,29,5,.35)
        props['Metal'].box(e,n-12.5,h+.25,10,3,.3)
        props['Blue'].box(e,n-12,h+3,.4,4,5.5)
        props['Metal'].box(e+12,n+8,h-.3,18,2.3,2.5)
        for side in [-1,1]:
            props['Dark'].tube(e+side*7,n+.5,h-1.1,.95,3)
            props['Dark'].box(e+side*2.5,n-3,h-2,.75,.8,1.8)
    for k,m in props.items():m.save('AirportProps_'+k,k,rows)
    report=dict(schema=2,coordinate_system='Unreal X north/Y east/Z up centimeters',building_source=str(building_source),building_sources=len(data),building_parts=count,courtyard_holes=sum(len(b.get('holes',[])) for b in data),skipped_building_ids=skipped,aerial_tiles=len(aerial),runways=6,rooftop_hvac=hvac,approximate_parked_aircraft=22,meshes=rows,total_triangles=sum(r['triangles'] for r in rows),source_sha256={building_source.name:hashlib.sha256(building_source.read_bytes()).hexdigest(),'aerial.json':hashlib.sha256((ROOT/'SourceAssets/aerial.json').read_bytes()).hexdigest()})
    report.update(generated_courtyard_holes=generated_holes,roof_source_area_m2=roof_source_area,roof_generated_area_m2=roof_generated_area)
    (OUT/'geometry-manifest.json').write_text(json.dumps(report,indent=2))
    print(json.dumps({k:v for k,v in report.items() if k!='meshes'}))

if __name__=='__main__':main()
