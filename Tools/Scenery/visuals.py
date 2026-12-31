from common import *
a,cfg=arguments();w=a.workspace
run(w,'prepare_city_ground_visuals.py','--towns')
subprocess.run([sys.executable,str(PROJECT/'Tools/Scenery/airport_paving.py'),'--profile',str(a.profile),'--workspace',str(w)],check=True,cwd=PROJECT)
p=w/'SceneryRuntime/RegionalCities/Ground/visuals-index.json';j=read(p);result(w,'visuals',atlases=len(j['tiles']),index_sha256=sha(p),method=j['method'])
