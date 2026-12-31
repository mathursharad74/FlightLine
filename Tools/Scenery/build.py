"""Build/cook/archive a separate Windows package; never replace the playable release."""
from common import *
from file_workers import each
a,cfg=arguments();w=a.workspace;engine=Path('C:/Program Files/Epic Games/UE_5.8');candidate=(PROJECT/cfg['candidate_build']).resolve();candidate.relative_to(PROJECT)
assert candidate!=PROJECT/cfg['canonical_build']
archive=w/'Packaged';uat=engine/'Engine/Build/BatchFiles/RunUAT.bat'
previous_path=w/'results/build.json';previous=read(previous_path) if previous_path.exists() else None
reuse=False
if previous and (candidate/'Flightline/Binaries/Win64/Flightline.exe').exists() and (w/'build-source-manifest.json').exists():
 old_sources=read(w/'build-source-manifest.json')
 same_config=all((PROJECT/name).exists() and sha(PROJECT/name)==digest for name,digest in old_sources.items() if name.startswith('Config/'))
 content_unchanged=all(p.stat().st_mtime<=previous_path.stat().st_mtime for p in (PROJECT/'Content').rglob('*') if p.is_file()) and (PROJECT/'Flightline.uproject').stat().st_mtime<=previous_path.stat().st_mtime
 reuse=same_config and content_unchanged and sha(candidate/'Flightline/Binaries/Win64/Flightline.exe')==previous['build_sha256'] and (w/'candidate-runtime-manifest.json').exists()
subprocess.run([str(engine/'Engine/Build/BatchFiles/Build.bat'),'FlightlineEditor','Win64','Development',f'-Project={PROJECT/"Flightline.uproject"}','-WaitMutex','-NoUBA'],cwd=PROJECT,check=True)
if reuse:
 print('REUSE_FRESH_COOKED_ASSETS: config hashes unchanged, Content/project timestamps predate prior successful cook, prior executable identity verified; rebuilding native game and auditing all runtime files',flush=True)
 subprocess.run([str(engine/'Engine/Build/BatchFiles/Build.bat'),'Flightline','Win64','Development',f'-Project={PROJECT/"Flightline.uproject"}','-WaitMutex','-NoUBA'],cwd=PROJECT,check=True)
 target=candidate/'Flightline/Binaries/Win64/Flightline.exe';temporary=target.with_suffix('.exe.stage');shutil.copy2(PROJECT/'Binaries/Win64/Flightline.exe',temporary);temporary.replace(target)
 old={x['file']:x['sha256'] for x in read(w/'candidate-runtime-manifest.json')['files']}
 def update_runtime(row):
  target=candidate/'Flightline/SceneryRuntime'/row['file']
  if old.get(row['file'])==row['sha256'] and target.exists() and target.stat().st_size==row['bytes']:return
  target.parent.mkdir(parents=True,exist_ok=True);temporary=target.with_suffix(target.suffix+'.stage');shutil.copy2(w/'SceneryRuntime'/row['file'],temporary);assert sha(temporary)==row['sha256'];temporary.replace(target)
 for _ in each(update_runtime,read(w/'runtime-manifest.json')['files']):pass
else:
 subprocess.run([str(uat),'BuildCookRun',f'-project={PROJECT/"Flightline.uproject"}','-noP4','-platform=Win64','-clientconfig=Development','-build','-cook','-stage','-pak','-archive',f'-archivedirectory={archive}','-unattended','-utf8output','-AdditionalCookerOptions=-notraceserver','-NoUBA'],cwd=PROJECT,check=True)
 pack=archive/'Windows';assert (pack/'Flightline.exe').exists(),'Expected Windows archive missing'
 if not candidate.exists():pack.rename(candidate)
 else:
  cp=subprocess.run(['robocopy',str(pack),str(candidate),'/E','/COPY:DAT','/R:1','/W:1','/NFL','/NDL','/NJH','/NJS']);assert cp.returncode<8
def verify_packaged(row):
 p=candidate/'Flightline/SceneryRuntime'/row['file'];assert p.stat().st_size==row['bytes'] and sha(p)==row['sha256'],row['file']
 return row['file']
for count,_ in enumerate(each(verify_packaged,read(w/'runtime-manifest.json')['files']),1):
 if count%10000==0:print('PACKAGED_VERIFIED_FILES',count,flush=True)
exe=candidate/'Flightline/Binaries/Win64/Flightline.exe';assert exe.exists()
prefs={}
for rel in ('Controls/Logitech046D-C215-center.txt','Flightline/session-v1.json','Config/Windows/GameUserSettings.ini'):
 src=PROJECT/cfg['canonical_build']/'Flightline/Saved'/rel;dst=candidate/'Flightline/Saved'/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst);prefs[rel]=sha(dst);assert prefs[rel]==sha(src)
sources={p.relative_to(PROJECT).as_posix():sha(p) for folder in ('Source','Config') for p in (PROJECT/folder).rglob('*') if p.is_file()}
write(w/'build-source-manifest.json',sources)
temporary=w/'candidate-runtime-manifest.next.json';shutil.copy2(w/'runtime-manifest.json',temporary);temporary.replace(w/'candidate-runtime-manifest.json')
pak_hashes={p.name:sha(p) for p in (candidate/'Flightline/Content/Paks').glob('*') if p.is_file()}
result(w,'build',candidate=str(candidate),build_sha256=sha(exe),manifest_sha256=sha(w/'runtime-manifest.json'),source_manifest_sha256=sha(w/'build-source-manifest.json'),preserved_preferences=prefs,cooked_assets_sha256=pak_hashes,reused_cooked_assets=reuse,scope='Fresh native build and full packaged runtime hash audit; cooked assets reused only under source/config guards after prior fresh cook, otherwise freshly cooked/archived. Canonical package not promoted')
