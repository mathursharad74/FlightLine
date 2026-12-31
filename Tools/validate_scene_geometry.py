"""Independent pre-import geometry validation; emits a reviewable JSON report."""
import json, math, hashlib
from pathlib import Path

root=Path(__file__).resolve().parents[1]
folder=root/'SourceAssets/DerivedGeometry'
manifest=json.loads((folder/'geometry-manifest.json').read_text())
checks=[]
def check(name,passed,details):checks.append(dict(name=name,passed=bool(passed),details=details))
all_finite=True;all_index=True;all_hash=True;tris=0;areas=0;roof_area=0;runway_bounds=[]
for row in manifest['meshes']:
    path=folder/row['file'];all_hash &= hashlib.sha256(path.read_bytes()).hexdigest()==row['sha256']
    points=[];uv=[];faces=[]
    for line in path.read_text().splitlines():
        items=line.split()
        if not items:continue
        if items[0]=='v':points.append(tuple(map(float,items[1:])))
        elif items[0]=='vt':uv.append(tuple(map(float,items[1:])))
        elif items[0]=='f':faces.append([tuple(map(int,s.split('/'))) for s in items[1:]])
    all_finite &= all(math.isfinite(v) for p in points+uv for v in p)
    all_index &= all(1<=v<=len(points) and 1<=t<=len(uv) for f in faces for v,t in f)
    tris+=len(faces)
    if row['name'].startswith('City_') and row['material']=='Roof':
        for face in faces:
            p=[points[f[0]-1] for f in face]
            roof_area+=abs((p[1][0]-p[0][0])*(p[2][1]-p[0][1])-(p[1][1]-p[0][1])*(p[2][0]-p[0][0]))/20000
    if row['name'].startswith('Aerial_'):
        assert all(-1e-7<=v<=1.0000001 for p in uv for v in p),'Out of geographic UV range'
        for face in faces:
            p=[points[f[0]-1] for f in face]
            areas+=abs((p[1][0]-p[0][0])*(p[2][1]-p[0][1])-(p[1][1]-p[0][1])*(p[2][0]-p[0][0]))/20000
    if row['name']=='Runway_0':
        runway_bounds=[min(p[i] for p in points) for i in range(3)]+[max(p[i] for p in points) for i in range(3)]
check('All mesh coordinates and UV finite',all_finite,len(manifest['meshes']))
check('All triangle indices valid',all_index,tris)
check('Generated file hashes intact',all_hash,len(manifest['meshes']))
check('Triangle totals match manifest',tris==manifest['total_triangles'],tris)
aerial=json.loads((root/'SourceAssets/aerial.json').read_text())
expected=sum((p['x1']-p['x0'])*(p['z1']-p['z0']) for a in aerial for p in a['pieces'])
check('Aerial triangle area matches geographic source',abs(areas-expected)<1,'%.3f versus %.3f m2'%(areas,expected))
check('Runway19/01 geographic placement',runway_bounds[0]<-79000 and runway_bounds[3]>206000 and runway_bounds[1]<-100000,runway_bounds)
source_path=Path(manifest.get('building_source',str(root/'SourceAssets/buildings.json')))
source=json.loads(source_path.read_text())
check('Building source identity',hashlib.sha256(source_path.read_bytes()).hexdigest()==manifest['source_sha256'].get(source_path.name),str(source_path))
check('Building footprint coverage',manifest['building_parts']+len(manifest['skipped_building_ids'])==len(source) and len(manifest['skipped_building_ids'])<=10,dict(source=len(source),rendered=manifest['building_parts'],omitted=manifest['skipped_building_ids']))
if manifest.get('schema',1)>=2:
    source_holes=sum(len(b.get('holes',[])) for b in source)
    check('All courtyard holes preserved',manifest['generated_courtyard_holes']==source_holes and manifest['courtyard_holes']==source_holes,dict(source=source_holes,generated=manifest['generated_courtyard_holes']))
    expected_roof=manifest['roof_source_area_m2']
    check('Actual OBJ roof area excludes courtyard openings',abs(roof_area-expected_roof)<max(.1,expected_roof*1e-7),dict(expected_m2=expected_roof,actual_obj_m2=roof_area))
check('Bounded draw meshes',len(manifest['meshes'])<400,len(manifest['meshes']))
report=dict(passed=all(c['passed'] for c in checks),checks=checks,scope='Generated geometry prior to Unreal import; engine transforms/rendering require separate validation.')
(root/'Saved/Flightline-geometry-validation.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
raise SystemExit(0 if report['passed'] else 1)
