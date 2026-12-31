"""Preserve City polygon holes and category provenance; never overwrite active source."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT.parents[1]/'work/realism/buildings.json'
def area(p):return sum(p[i][0]*p[(i+1)%len(p)][1]-p[(i+1)%len(p)][0]*p[i][1] for i in range(len(p)))/2
def inside(p,r):
    x,y=p; odd=False
    for a,b in zip(r,r[1:]+r[:1]):
        if (a[1]>y)!=(b[1]>y) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]:odd=not odd
    return odd
def canonical(r):return tuple(sorted(tuple(p) for p in r))
def main():
    raw=json.loads(RAW.read_text())['features'];out=[];seen={};removed={};duplicates=0
    origin=json.loads((ROOT.parents[0]/'flightline/boston-data.json').read_text())['origin']
    # Millimeter storage avoids collapsing close source vertices into crossing
    # courtyard edges. Precision here is storage, not a survey accuracy claim.
    def xy(p):return [round((p[0]-origin['lon'])*82300,3),round((p[1]-origin['lat'])*111320-800,3)]
    for f in raw:
        a=f['attributes'];kind=a.get('IEL_TYPE')
        if kind not in ('BLDG','OUTBLDG'):
            removed[kind]=removed.get(kind,0)+1;continue
        source=next((k for k in ('ELEVATION_GROUND_LEVEL','BUILDING_HEIGHT_2010','PART_HEIGHT') if (a.get(k) or 0)>0),None)
        height=round(max(3,min(300,(a[source] if source else 25)*.3048006096012192)),1)
        rings=[r[:-1] if r[0]==r[-1] else r for r in f['geometry']['rings']]
        outer=[r for r in rings if len(r)>=3 and area(r)<0];holes=[r for r in rings if len(r)>=3 and area(r)>0]
        for index,r in enumerate(outer):
            attached=[h for h in holes if inside(h[0],r)]
            row=dict(id=a['OBJECTID'],part_index=index,building_id=a.get('BUILDING_ID'),part_id=a.get('PART_ID'),category=kind,name=a.get('PART_ADDRESS') or '',height=height,height_source=source or 'fallback_25ft',points=[xy(p) for p in r],holes=[[xy(p) for p in h] for h in attached],source='City of Boston DOIT.buildings')
            key=(canonical(row['points']),tuple(sorted(canonical(h) for h in row['holes'])))
            if key in seen:
                duplicates+=1;prior=out[seen[key]]
                if row['height']>prior['height']:out[seen[key]]=row
            else:seen[key]=len(out);out.append(row)
    (ROOT/'SourceAssets/buildings-corrected.json').write_text(json.dumps(out,separators=(',',':')))
    report=dict(raw_features=len(raw),output_polygons=len(out),output_holes=sum(len(b['holes']) for b in out),excluded_categories=removed,exact_rounded_duplicate_polygons_removed=duplicates,height_unit='US survey foot converted to meter',duplicate_policy='identical outer and hole geometry keep highest roofline',limitations='No geographic airport boundary filtering; elevated structures excluded pending geometry-specific models. Municipal data currency not reconciled against current imagery.')
    (ROOT/'Tools/building-correction-summary.json').write_text(json.dumps(report,indent=2));print(report)
if __name__=='__main__':main()
