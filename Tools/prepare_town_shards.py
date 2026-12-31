"""Prepare disjoint town envelopes in bounded parallel worker processes; keep resumable identities."""
from pathlib import Path
import sys,json,hashlib,subprocess,concurrent.futures as cf
r=Path(__file__).resolve().parents[1];s=r/'SourceAssets/RegionalCities';t=r/'SourceAssets/RegionalTowns';shards=t/'Shards';shards.mkdir(exist_ok=True);logs=t/'logs';logs.mkdir(exist_ok=True)
from scenery_regions import expansion_regions
plan=expansion_regions(r,json.loads((s/'urban-acquisition-plan.json').read_text(encoding='utf-8'))['regions'])
assert json.loads((s/'acquisition-report.json').read_text(encoding='utf-8'))['complete'];ground=json.loads((r/'SceneryRuntime/RegionalCities/Ground/index.json').read_text(encoding='utf-8'));assert ground.get('town_support_complete') or '--us-only' in sys.argv
if '--us-only' in sys.argv:plan=[x for x in plan if x['key'].startswith('towns-us-')]
if '--qc-only' in sys.argv:plan=[x for x in plan if x['key'].startswith('towns-qc-')]
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
base={'script':sha(r/'Tools/prepare_city_buildings.py'),'legacy':sha(r/'SourceAssets/buildings-corrected.json')}

def run(reg):
 key=reg['key'];out=shards/key;nearby=[(x['key'],x['file'],x['sha256']) for x in ground['tiles'] if reg['bbox'][0]-.125<=x['key'][0]/8<=reg['bbox'][2]+.125 and reg['bbox'][1]-.125<=x['key'][1]/8<=reg['bbox'][3]+.125];identity={**base,'ground':hashlib.sha256(json.dumps(nearby,sort_keys=True).encode()).hexdigest(),'region':reg,'sources':{k:json.loads((s/'overture'/(key+'-'+k+'.source.json')).read_text(encoding='utf-8'))['sha256'] for k in ['building','building_part']}}
 if (out/'shard-identity.json').exists() and json.loads((out/'shard-identity.json').read_text(encoding='utf-8'))==identity:return key,'cached'
 with (logs/(key+'.log')).open('w',encoding='utf-8') as f:p=subprocess.run([sys.executable,str(r/'Tools/prepare_city_buildings.py'),'--shard='+key],stdout=f,stderr=subprocess.STDOUT,cwd=r)
 assert p.returncode==0,(key,p.returncode);j=json.loads((out/'index.json').read_text(encoding='utf-8'));assert j['complete_acquisition'];assert all(j['counts'].get(k,0)==0 for k in ['failed_triangulation','roof_area_failures']), (key,j['counts']);gaps=j['counts'].get('no_ground_omitted',0)
 if gaps:
  exception=json.loads((t/'coverage-exceptions.json').read_text(encoding='utf-8'));diagnostic=[json.loads(x) for x in (out/'ground-gaps.jsonl').read_text(encoding='utf-8').splitlines()];assert key==exception['shard'] and len(diagnostic)==gaps==len(exception['unresolved_offshore_structures']) and {x['id'] for x in diagnostic}=={x['id'] for x in exception['unresolved_offshore_structures']},(key,'Unaccounted ground gap')
 (out/'shard-identity.json').write_text(json.dumps(identity,indent=2),encoding='utf-8');return key,j['counts'].get('baked_parts',0)
with cf.ThreadPoolExecutor(max_workers=int(next((x.split('=',1)[1] for x in sys.argv if x.startswith('--workers=')),4))) as pool:
 for i,f in enumerate(cf.as_completed([pool.submit(run,x) for x in plan])):
  key,n=f.result();print('TOWN_SHARD',i+1,'/',len(plan),key,n,flush=True)
print('ALL_TOWN_SHARDS_COMPLETE',len(plan),flush=True)
