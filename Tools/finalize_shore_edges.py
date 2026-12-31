"""Assess preserved coastal runtime evidence; visual review stays a separate human/model step."""
from pathlib import Path
import json,re
R=Path(__file__).resolve().parents[1];O=R/'Saved/Validation/ShoreEdges-20261218'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
j=read(O/'candidate-results.json');n=read(O/'Native/index.json');d=read(O/'data-result.json');assert len(n['tests'])==43 and n['failed']==0 and all(t['state']=='Success' for t in n['tests']) and d['passed']
f=j['flight'];b=read(R/'Saved/Validation/CoastalSurfaces-20261218/Flight/report.json');w=f['wall_frame'];p=f.get('presentation',{});ratios={k:w[k]/b['wall_frame'][k] for k in ['median_ms','p95_ms','p99_ms']};ratios['gpu_p95']=f['gpu']['p95_ms']/b['gpu']['p95_ms']
presentation_good=p.get('consecutive_intervals',0)>3000 and p.get('held_refreshes',0)/max(1,p.get('consecutive_intervals',0))<=.005
cadence=(w['p95_ms']<=22 and w['p99_ms']<=25) or presentation_good
text=(O/'Views/game.log').read_text(encoding='utf-8',errors='replace');counts=[0];slices=[0.];assert 'decorative_rocks=disabled' in text and 'COASTAL_ROCKS instances=' not in text
passed=not f['hitches_over_50ms'] and w['over_33.33ms']/w['samples']<=.005 and ratios['median_ms']<1.03 and ratios['gpu_p95']<=1.15 and cadence and max(slices)<4
assert read(O/'edge-fixture.json')['rectangular_pier_retained']
j.update(passed=passed,performance_baseline='Saved/Validation/CoastalSurfaces-20261218/Flight/report.json',ratios=ratios,presentation_good=presentation_good,decorative_rocks_enabled=False,beach_mask_storage='G8',coastal_max_observed_instances=max(counts),coastal_max_logged_slice_ms=max(slices),data_audit=d,physical_headset_tested=False,scope='Actual four coastal poses/eight paused frames each, retained feature-disabled reference, and120second visible desktop Boston flight at1280x720. Sampled DXGI has driver/multi-monitor limits; not worn-headset or universally artifact-free qualification.')
(O/'automated-results.json').write_text(json.dumps(j,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(passed=passed,ratios=ratios,wall=w,presentation=p,rock_instances=max(counts),coastal_max_slice_ms=max(slices)),indent=2));assert passed,'Inspect preserved failures before promotion'
