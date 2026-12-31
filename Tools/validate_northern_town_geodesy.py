from pathlib import Path
import sys,json
r=Path(__file__).resolve().parents[1];sys.path.insert(0,str(r/'Tools/CityPython'));from pyproj import CRS,Transformer
proj=Transformer.from_crs(4326,CRS.from_proj4('+proj=aeqd +lat_0=42.35105816666667 +lon_0=-71.01179388888889 +y_0=-800 +ellps=WGS84 +units=m'),always_xy=True);points=[]
for lat,lon in [(62.5,-73.5),(61.6,-71.96),(62.417,-77.9),(51.426,-57.13)]:
 e,n=proj.transform(lon,lat);points.append((lat,lon,e,n))
p=r/'Source/Flightline/Tests/FlightlineRegionalAutomation.cpp';s=p.read_text(encoding='utf-8-sig');needle='{42.6376,-73.1661,-176674.783991746,33271.826389766}};';replacement='{42.6376,-73.1661,-176674.783991746,33271.826389766},'+','.join('{'+','.join(format(v,'.12f') for v in a)+'}' for a in points)+'};';assert needle in s;s=s.replace(needle,replacement).replace('Roundtrip below1cm across four states','Roundtrip below1cm across six states and far-north Quebec');s=s.replace('double Lat,Lon;TestFalse(TEXT("Invalid infinity rejected")','double Lat,Lon;TestTrue(TEXT("Expanded3,000km chart boundary accepted"),FlightlineGeo::Direct(FlightlineGeo::Lat0,FlightlineGeo::Lon0,3000000,0,Lat,Lon));TestFalse(TEXT("Beyond expanded chart domain rejected"),FlightlineGeo::Direct(FlightlineGeo::Lat0,FlightlineGeo::Lon0,3000001,0,Lat,Lon));TestFalse(TEXT("Invalid infinity rejected")');p.write_text(s,encoding='utf-8')
# Northern actual solver starts use real compiled JSBSim and an independent projection reference.
sys.path.insert(0,str(r/'FdmRuntime'));from backend import Aircraft;rows=[]
for lat,lon,e,n in points:
 a=Aircraft('f16');a.reset({'coordinate_mode':'wgs84-aeqd-orthometric-v2','x':e,'z':-n,'y':2600,'heading':45,'ias':300,'terrain_elevation_m':300,'reset_id':71});b=a.state();assert abs(b['geodetic_latitude_deg']-lat)<1e-8 and abs(b['geodetic_longitude_deg']-lon)<1e-8
 for _ in range(240):a.step()
 c=a.state();assert not c['error'] and c['unlimited_fuel'];rows.append({'lat':lat,'lon':lon,'source_east_m':e,'source_north_m':n,'distance_m':((c['x']-b['x'])**2+(c['z']-b['z'])**2)**.5})
p=r/'Saved/Validation/AllTowns-20261215/northern-source-solver.json';p.write_text(json.dumps({'passed':True,'cases':rows,'projection_reference':'Independent PROJ ellipsoidal AEQD; compiled JSBSim four2second flights'},indent=2),encoding='utf-8');print('Far-north solver/PROJ starts passed')
