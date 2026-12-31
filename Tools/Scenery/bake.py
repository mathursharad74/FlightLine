from common import *
a,cfg=arguments();w=a.workspace
run(w,'prepare_town_shards.py','--workers='+str(cfg['workers']['bake']))
keys=read(w/'expansion-keys.json');parts=0
for key in keys:
 p=w/'SourceAssets/RegionalTowns/Shards'/key/'index.json';j=read(p);assert j['complete_acquisition'];assert j['counts'].get('no_ground_omitted',0)==0,(key,'Unresolved ground placement; see ground-gaps.jsonl');parts+=j['counts'].get('baked_parts',0)
result(w,'bake',shards=len(keys),new_parts=parts,shard_identities={key:sha(w/'SourceAssets/RegionalTowns/Shards'/key/'shard-identity.json') for key in keys})
