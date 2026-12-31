from common import *
a,cfg=arguments();w=a.workspace
run(w,'acquire_regional_cities.py');run(w,'acquire_city_roads.py')
s=w/'SourceAssets/RegionalCities';b=read(s/'acquisition-report.json');roads=read(s/'roads-acquisition-report.json');assert b['complete'] and roads['complete']
result(w,'acquire',building_water_sources=len(b['files']),road_sources=len(roads['files']),buildings_sha256=sha(s/'acquisition-report.json'),roads_sha256=sha(s/'roads-acquisition-report.json'))
