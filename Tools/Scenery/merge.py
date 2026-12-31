from common import *
a,cfg=arguments();w=a.workspace;base=read(w/'baseline.json');assert sha(Path(base['runtime_root'])/'index.json')==base['index_sha256'],'Playable baseline changed; do not merge incompatible generations'
os.environ['FLIGHTLINE_SCENERY_BASE_RUNTIME']=base['runtime_root'];run(w,'merge_town_shards.py')
p=w/'SceneryRuntime/RegionalCities/index.json';j=read(p)
j.update(regions=cfg['regions'],coverage_scope='Full requested administrative footprint queries across '+', '.join(cfg['regions'])+'. Mapped parts >=12m2, including rural settlements; source omissions and explicit height estimates remain. Measured terrain covers the full profile tile plan; source nodata and native vertical datums remain explicit. Cartographic roads/water are not photogrammetry or detailed traffic/bridge geometry.')
write(p,j);write(w/'SourceAssets/RegionalCities/bake-report.json',j)
result(w,'merge',parts=j['counts']['baked_parts'],settlements=len(j['cities']),tiles=len(j['tiles']),index_sha256=sha(p))
