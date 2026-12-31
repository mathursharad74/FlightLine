"""Cheap scenery admission checks; never download or clone data when blocked."""
from pathlib import Path
import json,shutil
def inspect(project,profile):
 target=Path(profile.get('storage_root',project));probe=target
 while not probe.exists() and probe!=probe.parent:probe=probe.parent
 usage=shutil.disk_usage(probe);free=usage.free/1024**3;budget=profile.get('storage_budget_gib',0);reserve=profile.get('free_space_reserve_gib',0);reasons=[]
 if budget and free<budget+reserve:reasons.append(f'Storage: {free:.1f}GiB free; provisional budget {budget}+{reserve}GiB reserve')
 if profile.get('requires_global_coordinates'):
  capability=Path(project)/'SceneryRuntime/National/compatibility.json'
  if not capability.exists() or not json.loads(capability.read_text()).get('global_sector_runtime_integrated'):reasons.append('National ECEF/local-sector runtime and geoid integration are not accepted; legacy Boston chart must not be stretched')
 if profile.get('bulk_generation_enabled') is False:reasons.append('Bulk generation remains disabled until national storage/source/runtime preflight is accepted')
 return {'schema':1,'profile':profile['name'],'regions':profile['regions'],'free_gib':round(free,2),'provisional_budget_gib':budget,'reserve_gib':reserve,'admitted':not reasons,'blocking_reasons':reasons,'downloads_started':False}
