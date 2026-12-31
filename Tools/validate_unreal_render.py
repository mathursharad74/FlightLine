"""Check actual renderer evidence completeness; no claim of visual fidelity from JSON."""
import argparse,json,math,struct,sys
from pathlib import Path
parser=argparse.ArgumentParser()
parser.add_argument('--saved',type=Path,default=Path(__file__).resolve().parents[1]/'Saved'/'Validation')
args=parser.parse_args();checks=[]
def check(name,passed,detail):checks.append(dict(name=name,passed=bool(passed),detail=detail))
for report_name in ['unreal-performance.json','unreal-capture-stability.json']:
 path=args.saved/report_name
 if not path.is_file():check(report_name+' exists',False,str(path));continue
 report=json.loads(path.read_text(encoding='utf-8-sig'))
 check(report_name+' GPU adapter recorded',bool(report.get('adapter')),report.get('adapter'))
 check(report_name+' actual rendering RHI',report.get('rhi') not in [None,'Unavailable','Null'],report.get('rhi'))
 if report_name=='unreal-performance.json':
  fixtures=report.get('fixtures',[])
  check('Three actual scene fixture measurements',len(fixtures)==3,[f.get('fixture') for f in fixtures])
  for f in fixtures:
   for prefix in ['frame','gpu']:
    values=[f.get(prefix+'_median_ms',float('nan')),f.get(prefix+'_p95_ms',float('nan'))]
    check(f"{f.get('fixture')} {prefix} timing evidence",f.get(prefix+'_samples',0)>10 and all(math.isfinite(v) and v>0 for v in values),dict(samples=f.get(prefix+'_samples',0),median_ms=values[0],p95_ms=values[1]))
  route_captures=report.get('captures',[])
  check('Three moving-route scene screenshots',len(route_captures)==3,[c.get('file') for c in route_captures])
  for capture in route_captures:
   file=args.saved/capture['file'];valid=False;size=None
   if file.is_file():
    data=file.read_bytes()
    if data[:8]==b'\x89PNG\r\n\x1a\n' and len(data)>24:
     size=struct.unpack('>II',data[16:24]);valid=size==(1920,1080)==(capture.get('width'),capture.get('height'))
   check('Saved actual route PNG '+capture['file'],capture.get('saved',False) and valid,dict(path=str(file),dimensions=size))
 else:
  captures=report.get('captures',[])
  check('Six requested cockpit and paused-frame captures',len(captures)==6,[c.get('file') for c in captures])
  for capture in captures:
   file=args.saved/capture['file'];valid=False;size=None
   if file.is_file():
    data=file.read_bytes()
    if data[:8]==b'\x89PNG\r\n\x1a\n' and len(data)>24:
     size=struct.unpack('>II',data[16:24]);valid=size==(capture.get('width'),capture.get('height')) and size==(1920,1080)
   check('Saved actual PNG '+capture['file'],capture.get('saved',False) and valid,dict(path=str(file),dimensions=size))
  comparisons=[c for c in captures if 'mean_absolute_rgb_byte_delta' in c]
  check('Two independent paused-frame difference measurements',len(comparisons)==2,[{k:c[k] for k in ['file','mean_absolute_rgb_byte_delta','changed_pixel_fraction','max_rgb_byte_delta']} for c in comparisons])
report=dict(scope='Rendered evidence completeness only. Timing values and pixel differences are measurements, not visual quality or stability acceptance guarantees.',checks=checks,passed=sum(c['passed'] for c in checks),total=len(checks))
out=Path(__file__).resolve().parent/'unreal-render-evidence-results.json';out.write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2));sys.exit(0 if all(c['passed'] for c in checks) else 1)
