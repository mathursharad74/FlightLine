"""Real compiled JSBSim fuel-freeze acceptance, runnable against staged runtime."""
from pathlib import Path
import sys,json,math
runtime=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'FdmRuntime'
sys.path.insert(0,str(runtime))
from backend import Aircraft,DT
checks=[]
def check(name,ok,**values):
 checks.append(dict(name=name,passed=bool(ok),**values));assert ok,(name,values)
def run(a,seconds):
 for _ in range(round(seconds/DT)):a.step()
 return a.state()
a=Aircraft();initial=a.state()['fuel_lb'];a.controls({'throttle':1});s=run(a,60)
check('Full-afterburner fuel fixed for60sim seconds',abs(s['fuel_lb']-initial)<1e-6,before_lb=initial,after_lb=s['fuel_lb'])
check('Afterburner produces actual thrust',s['afterburner'] and s['thrust_lbf']>10000,thrust_lbf=s['thrust_lbf'])
a.reset({});initial=a.state()['fuel_lb'];s=run(a,600)
check('Ten-minute trimmed flight retains fuel and trim',abs(s['fuel_lb']-initial)<1e-6 and abs(s['ias']-300)<5 and abs(s['alt_ft']-5000)<100,fuel_lb=s['fuel_lb'],ias=s['ias'],altitude_ft=s['alt_ft'])
for mode in ['runway','airborne']:
 a.reset({'mode':mode});before=a.state()['fuel_lb'];s=run(a,5);check('Unlimited persists on '+mode+' reset',s['unlimited_fuel'] and abs(s['fuel_lb']-before)<1e-6)
limited=Aircraft(unlimited_fuel=False);before=limited.state()['fuel_lb'];limited.controls({'throttle':1});s=run(limited,20);check('Limited-fuel control proves engine consumes fuel',s['fuel_lb']<before-10,before_lb=before,after_lb=s['fuel_lb'])
# Demonstrate reserve cannot run out despite active engine fuel demand.
a=Aircraft();a.controls({'throttle':1});run(a,15)
props=[p.split(' (')[0] for p in a.f.get_property_catalog() if 'contents-lbs (RW)' in p]
for p in props:a.f[p]=.1
run(a,.1);before=a.state()['fuel_lb'];s=run(a,20);check('Tiny finite reserves never exhaust or starve engine',abs(s['fuel_lb']-before)<1e-6 and s['thrust_lbf']>10000,before_lb=before,after_lb=s['fuel_lb'],thrust_lbf=s['thrust_lbf'])
report=Path(__file__).resolve().parents[1]/'Saved/Validation/UnlimitedFuel-20261215';report.mkdir(parents=True,exist_ok=True);out=report/('packaged.json' if runtime.parent.name=='Flightline' else 'source.json');out.write_text(json.dumps({'passed':True,'runtime':str(runtime),'checks':checks},indent=2),encoding='utf-8');print(out.read_text())
