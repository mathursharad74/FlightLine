import sys,math,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'FdmRuntime'))
from backend import Aircraft
checks=[]
for axis,rate in [('aileron','p'),('elevator','q')]:
 for direction in (-1,1):
  a=Aircraft('f16');a.controls({axis:direction})
  for _ in range(12):a.step()
  s=a.state();fields={k:s[k] for k in ('left_aileron_deg','right_aileron_deg','elevator_deg')}
  ok=all(math.isfinite(v) and abs(v)<=25.01 for v in fields.values()) and s[rate]*direction>0
  if axis=='aileron':ok=ok and fields['left_aileron_deg']*direction>0 and fields['right_aileron_deg']*direction<0
  checks.append(dict(axis=axis,command=direction,passed=ok,body_rate=s[rate],actuators=fields))
p=Path('Saved/Validation/ControlsVisuals-20261214');p.mkdir(parents=True,exist_ok=True);(p/'solver.json').write_text(json.dumps(checks,indent=2));print(json.dumps(checks,indent=2));raise SystemExit(0 if all(x['passed'] for x in checks) else 1)
