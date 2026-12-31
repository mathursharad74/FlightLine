from common import *
a,cfg=arguments();w=a.workspace;w.mkdir(parents=True,exist_ok=True)
# Separate all mutable outputs from the playable package and project source data.
(w/'Tools').mkdir(exist_ok=True)
for pattern in ('*.py','*.ps1'):
 for p in (PROJECT/'Tools').glob(pattern):shutil.copy2(p,w/'Tools'/p.name)
if (w/'initialized.json').exists():
 result(w,'initialize',workspace=str(w),baseline=read(w/'baseline.json'));sys.exit(0)
copy_file(PROJECT/'FdmRuntime/geography.py',w/'FdmRuntime/geography.py')
copy_file(PROJECT/'SourceAssets/buildings-corrected.json',w/'SourceAssets/buildings-corrected.json')
clone(PROJECT/'SourceAssets/RegionalCities',w/'SourceAssets/RegionalCities',link=True)
for name in ('US.zip','CA.zip','US.source.json','CA.source.json','coverage-exceptions.json','settlement-start-overrides.json'):
 p=PROJECT/'SourceAssets/RegionalTowns'/name
 if p.exists():copy_file(p,w/'SourceAssets/RegionalTowns'/name,link=name.endswith('.zip'))
clone(PROJECT/'SourceAssets/Northeast/usgs-1arcsecond',w/'SourceAssets/Northeast/usgs-1arcsecond',link=True)
clone(PROJECT/'SourceAssets/RegionalTowns/ground-sources',w/'SourceAssets/RegionalTowns/ground-sources',link=True)
clone(PROJECT/'SceneryRuntime/Northeast',w/'SceneryRuntime/Northeast',link=True)
src=PROJECT/'WindowsBuild-VR-Candidate/Flightline/SceneryRuntime/RegionalCities';dst=w/'SceneryRuntime/RegionalCities'
# Physical copy: generators may replace ground/cartography or merge shared tiles.
p=subprocess.run(['robocopy',str(src),str(dst),'/E','/COPY:DAT','/DCOPY:DAT','/R:1','/W:1','/MT:8','/NP','/NFL','/NDL','/NJH','/NJS']);assert p.returncode<8,p.returncode
baseline=read(PROJECT/'Saved/Validation/Density-20261216/release.json')
write(w/'baseline.json',{'runtime_root':str(src),'index_sha256':sha(src/'index.json'),'build_sha256':baseline['build_sha256']})
for name in ('city-inventory.json','urban-acquisition-plan.json'):
 copy_file(PROJECT/'SourceAssets/RegionalCities'/name,w/'SourceAssets/PipelineBaseline'/name)
write(w/'initialized.json',{'complete':True,'baseline':read(w/'baseline.json')})
result(w,'initialize',workspace=str(w),baseline=read(w/'baseline.json'))
