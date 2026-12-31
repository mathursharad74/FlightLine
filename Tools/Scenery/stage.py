"""Publish audited loose runtime data to the source project, preserving the playable package."""
from common import *
from file_workers import each
a,cfg=arguments();w=a.workspace
assert read(w/'results/audit.json')['passed'] and sha(w/'runtime-manifest.json')==read(w/'results/audit.json')['manifest_sha256']
destination_root=(PROJECT/'SceneryRuntime').resolve();checked_parents=set()
def copy_verified(row):
 relative=Path(row['file']);assert not relative.is_absolute() and '..' not in relative.parts
 p=PROJECT/'SceneryRuntime'/relative
 if p.parent not in checked_parents:p.parent.resolve().relative_to(destination_root);checked_parents.add(p.parent)
 if p.exists() and p.stat().st_size==row['bytes'] and sha(p)==row['sha256']:return row['file']
 p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix(p.suffix+'.scenery-stage');shutil.copy2(w/'SceneryRuntime'/relative,tmp);assert tmp.stat().st_size==row['bytes'] and sha(tmp)==row['sha256'],row['file'];tmp.replace(p)
 return row['file']
for count,_ in enumerate(each(copy_verified,read(w/'runtime-manifest.json')['files']),1):
 if count%10000==0:print('SOURCE_STAGE_FILES',count,flush=True)
result(w,'stage',manifest_sha256=sha(w/'runtime-manifest.json'),canonical_package_unchanged=True)
