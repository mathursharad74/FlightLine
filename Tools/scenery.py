"""Profile-driven Flightline scenery generation; no model needed between stages."""
from pathlib import Path
import argparse,datetime,hashlib,json,os,subprocess,sys
ROOT=Path(__file__).resolve().parents[1]
STAGES=('initialize','plan','airports','acquire','airfield_geometry','ground','airport_heights','bake','merge','visuals','audit','stage','build','validate')
HELPERS={'acquire':['acquire_regional_cities.py','acquire_city_roads.py'],'ground':['prepare_northeast_elevation.py'],'bake':['prepare_town_shards.py','prepare_city_buildings.py','scenery_regions.py'],'merge':['merge_town_shards.py','scenery_regions.py'],'visuals':['prepare_city_ground_visuals.py','scenery_regions.py']}
HELPERS['visuals'].append('Scenery/airport_paving.py')
HELPERS['stage']=['Scenery/file_workers.py'];HELPERS['build']=['Scenery/file_workers.py']
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,j):
 p.parent.mkdir(parents=True,exist_ok=True);t=p.with_suffix(p.suffix+'.tmp');t.write_text(json.dumps(j,indent=2)+'\n');t.replace(p)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def contained(p):
 p=p.resolve();p.relative_to(ROOT);return p
def checkpoint_outputs(stage,work,j):
 paths={
 'plan':[('SourceAssets/RegionalCities/urban-acquisition-plan.json','plan_sha256'),('SourceAssets/RegionalCities/city-inventory.json','catalogue_sha256'),('SourceAssets/RegionalCities/scenery-regions.geojson','regions_sha256')],
 'airports':[('SourceAssets/Airports/base-index.json','index_sha256')],
 'acquire':[('SourceAssets/RegionalCities/acquisition-report.json','buildings_sha256'),('SourceAssets/RegionalCities/roads-acquisition-report.json','roads_sha256')],
 'airfield_geometry':[('SourceAssets/AirportInfrastructure/enriched-index.json','index_sha256')],
 'airport_heights':[('SceneryRuntime/Airports/index.json','index_sha256')],
 'merge':[('SceneryRuntime/RegionalCities/index.json','index_sha256')],
 'visuals':[('SceneryRuntime/RegionalCities/Ground/visuals-index.json','index_sha256')]}
 try:
  for name,key in paths.get(stage,[]):
   p=work/name
   if not p.exists() or sha(p)!=j[key]:return False
  if stage=='bake':
   for key,digest in j['shard_identities'].items():
    p=work/'SourceAssets/RegionalTowns/Shards'/key/'shard-identity.json'
    if not p.exists() or sha(p)!=digest:return False
  return True
 except (OSError,KeyError):return False
def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('command',choices=['run','status','plan','preflight','terrain-color','terrain-color-audit','coastal-surfaces','coastal-audit','coastal-acquire']);a.add_argument('--profile',default='SceneryProfiles/northeast-great-lakes.json');a.add_argument('--through',choices=STAGES,default='validate');a.add_argument('--resume',action='store_true');a.add_argument('--dry-run',action='store_true');n=a.parse_args()
 profile=contained(ROOT/n.profile);cfg=read(profile);assert cfg['schema']==1
 if n.command in ('coastal-surfaces','coastal-audit','coastal-acquire'):
  if n.dry_run:print('Massachusetts historical mapped beaches/dunes/rocky shores only; runtime offline; terrain heights and water coverage retained');return
  names={'coastal-surfaces':['prepare_coastal_surfaces.py','prepare_coastal_art.py'],'coastal-audit':['validate_coastal_data.py'],'coastal-acquire':['acquire_coastal_surfaces.py']}
  for name in names[n.command]:subprocess.run([sys.executable,str(ROOT/'Tools'/name)],cwd=ROOT,check=True)
  return
 if n.command in ('terrain-color','terrain-color-audit'):
  if n.dry_run:print('NASA satellite terrain color; active profile only; existing photos preserved');return
  from Scenery.terrain_color import prepare
  prepare(ROOT,cfg,audit=n.command=='terrain-color-audit');return
 work=contained(ROOT/cfg['staging_directory']);work.relative_to(ROOT/'SceneryWork');assert work!=ROOT/'SceneryWork','Choose a named staging subdirectory';status=work/'pipeline-status.json'
 if n.command=='preflight' or (n.command=='run' and (cfg.get('storage_budget_gib') or cfg.get('requires_global_coordinates'))):
  sys.path.insert(0,str(ROOT/'Tools/Scenery'));from preflight import inspect
  admission=inspect(ROOT,cfg);write(work/'preflight.json',admission);print(json.dumps(admission,indent=2))
  if n.command=='preflight':return
  if not admission['admitted']:raise RuntimeError('Scenery preflight blocked; no bulk acquisition or baseline copy started. See preflight.json')
 if n.command=='status':
  if not status.exists():print(json.dumps({'state':'NOT_STARTED','next':'initialize'}));return
  current=read(status);compact={k:current.get(k) for k in ('state','active_stage','updated_utc','error') if current.get(k) is not None};compact['stages']={k:v['state'] for k,v in current['stages'].items()}
  progress=work/'ground-progress.json'
  if current.get('active_stage')=='ground' and progress.exists():compact['progress']=read(progress)
  promoted=work/'promoted.json';compact['canonical_promoted']=promoted.exists()
  if promoted.exists():compact['release']=read(promoted)
  print(json.dumps(compact,indent=2));return
 if n.command=='plan':n.dry_run=True
 lock=None
 if not n.dry_run:
  import msvcrt
  work.mkdir(parents=True,exist_ok=True);lock=(work/'pipeline.lock').open('a+b');lock.seek(0);lock.write(b'0');lock.flush();lock.seek(0)
  try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
  except OSError:raise RuntimeError('Another generator owns this workspace; use status instead of starting a second writer')
 state=read(status) if status.exists() else {'schema':1,'profile':str(profile.relative_to(ROOT)),'stages':{}}
 env=os.environ.copy();env.update(FLIGHTLINE_SCENERY_WORKSPACE=str(work),FLIGHTLINE_SCENERY_PROJECT=str(ROOT),FLIGHTLINE_SCENERY_PROFILE=str(profile),PYTHONUNBUFFERED='1',PYTHONPATH=str(ROOT/'Tools/CityPython')+os.pathsep+env.get('PYTHONPATH',''))
 for stage in STAGES[:STAGES.index(n.through)+1]:
  script=ROOT/'Tools/Scenery'/f'{stage}.py';identity={'profile':sha(profile),'script':sha(script) if script.exists() else None,'common':sha(ROOT/'Tools/Scenery/common.py'),'dependency':state['stages'].get(STAGES[STAGES.index(stage)-1],{}).get('result_sha256') if STAGES.index(stage) else None}
  identity['helpers']={name:sha(ROOT/'Tools'/name) for name in HELPERS.get(stage,[])}
  result=work/'results'/f'{stage}.json';old=state['stages'].get(stage,{})
  if stage not in ('audit','stage','build','validate') and n.resume and old.get('state')=='COMPLETE' and old.get('identity')==identity and result.exists() and sha(result)==old['result_sha256'] and checkpoint_outputs(stage,work,read(result)):
   print('CACHED',stage,flush=True);continue
  cmd=[sys.executable,str(script),'--profile',str(profile),'--workspace',str(work)]
  if n.dry_run:print(json.dumps({'stage':stage,'command':cmd,'implemented':script.exists()}));continue
  if not script.exists():raise RuntimeError(f'Stage not implemented: {stage}; no completeness claim')
  log=work/'logs'/f'{stage}.log';log.parent.mkdir(parents=True,exist_ok=True)
  state.pop('error',None);state.update(state='RUNNING',active_stage=stage,updated_utc=utc());state['stages'][stage]={'state':'RUNNING','identity':identity,'log':str(log.relative_to(ROOT))};write(status,state)
  print('RUNNING',stage,str(log),flush=True)
  with log.open('a',encoding='utf-8') as f:
   f.write('\nSTAGE START '+utc()+'\n');f.flush();p=subprocess.run(cmd,cwd=ROOT,env=env,stdout=f,stderr=subprocess.STDOUT)
  try:
   assert p.returncode==0,f'exit{p.returncode}'
   j=read(result);assert j['complete'] is True,'Missing complete stage result'
  except Exception as e:
   state.update(state='FAILED',error=f'{stage}: {e}',updated_utc=utc());state['stages'][stage]['state']='FAILED';write(status,state);raise RuntimeError(f'{stage} failed; inspect {log}; resume reuses per-file caches') from e
  state['stages'][stage].update(state='COMPLETE',result_sha256=sha(result));write(status,state);print('COMPLETE',stage,flush=True)
 if not n.dry_run:state.update(state='AWAITING_RENDERED_VISUAL_REVIEW' if n.through=='validate' else 'COMPLETE_THROUGH_'+n.through.upper(),updated_utc=utc());write(status,state)
if __name__=='__main__':main()
