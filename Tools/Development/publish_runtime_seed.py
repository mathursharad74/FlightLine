"""Storage-host preparation for a cloned development runtime, no new shares."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from backup_source import atomic_json,checked_copy,digest,no_link
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'CloudScenery'))
from cache_service import load_manifest

def main():
    root=Path(__file__).resolve().parents[2];client=root/'WindowsBuild-Cloud'
    manifest=client/'cloud-manifest.json.gz';identity=digest(manifest);m=load_manifest(manifest)
    shared=Path('C:/Users/Bose/Documents/Codex/FlightlineShared/SourceSeed/RuntimeSeed')/identity
    shared.mkdir(parents=True,exist_ok=True);no_link(shared)
    sources={'cloud-manifest.json.gz':manifest,'Flightline/cloud-source-images.json':client/'Flightline/cloud-source-images.json'}
    sources.update({'Flightline/'+name:client/'Flightline'/name for name in m['bootstrap']})
    records={}
    for name,source in sources.items():
        record={'bytes':source.stat().st_size,'sha256':digest(source)};target=shared/name;target.parent.mkdir(parents=True,exist_ok=True);no_link(target)
        if target.exists():
            if target.stat().st_size!=record['bytes'] or digest(target)!=record['sha256']:raise ValueError('immutable runtime seed differs: '+name)
        else:checked_copy(source,target,record)
        records[name]=record
    receipt=shared/'runtime-seed.json'
    atomic_json(receipt,{'schema':1,'dataset_sha256':identity,'files':records,'bytes':sum(r['bytes'] for r in records.values())})
    spec={'schema':1,'service_url':'http://192.168.1.5:8766/','manifest_sha256':identity,'seed_share':r'\\192.168.1.5\FlightlineSource\RuntimeSeed'+'\\'+identity,'seed_receipt_sha256':digest(receipt),'backup_store':r'\\192.168.1.5\FlightlineBackups','bulk_assets':r'\\192.168.1.5\FlightlineAssets'}
    atomic_json(Path(__file__).with_name('lan-runtime.json'),spec)
    atomic_json(root/'Saved/DevelopmentStorage/runtime-seed-preparation.json',{'share':spec['seed_share'],'files':len(records),'bytes':sum(r['bytes'] for r in records.values()),'receipt_sha256':spec['seed_receipt_sha256'],'target_pc_tested':False})
    print(json.dumps(spec,indent=2))

if __name__=='__main__':main()
