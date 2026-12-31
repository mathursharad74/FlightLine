"""Compare predeclared frame-time gates and actual added mapped detail."""
import json
from pathlib import Path
r=Path(__file__).resolve().parents[1]/'Saved/Validation/Density-20261216'
def read(p):
 b=p.read_bytes();return json.loads(b.decode('utf-16' if b[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'))
rows=[];passed=True
for city in ['Boston','NewYork','4941935']:
 a=read(r/'Baseline'/('Flight-'+city)/'unreal-live-flight-performance.json')
 b=read(r/'Adaptive'/('Flight-'+city)/'unreal-live-flight-performance.json')
 ratios={k:b['wall_frame'][k]/a['wall_frame'][k] for k in ('median_ms','p95_ms','p99_ms')}
 work=b['scenery_game_thread_work']
 ok=not b['hitches_over_50ms'] and b['solver_ready'] and b['distance_m']>15000 and ratios['median_ms']<=1.05 and ratios['p95_ms']<=1.05 and ratios['p99_ms']<=1.10
 row=dict(city=city,passed=ok,baseline=a['wall_frame'],adaptive=b['wall_frame'],ratios=ratios,
  baseline_max_parts=a['scenery_game_thread_work']['city_max_rendered_building_parts'],adaptive_work=work)
 passed&=ok;rows.append(row)
 print(city,'pass' if ok else 'FAIL','ratios',ratios,'extra mapped parts',work['density_max_extra_parts'],'peak/final level',work['density_peak_level'],work['density_final_level'])
gain=sum(x['adaptive_work']['density_max_extra_parts'] for x in rows)
passed&=gain>1000
j=dict(passed=passed,limits=dict(median_ratio=1.05,p95_ratio=1.05,p99_ratio=1.10,max_wall_ms=50),
 scope='Paired100second normal solver flights at1920x1080; original package versus adaptive candidate, first10s excluded. Noise tolerance is not a universal zero-cost guarantee.',flights=rows,total_observed_extra_parts=gain)
(r/'flight-comparison.json').write_text(json.dumps(j,indent=2)+'\n')
assert passed,'Density acceptance failed; reports retained; do not promote'
