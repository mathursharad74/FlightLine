from pathlib import Path
import xml.etree.ElementTree as E
import shutil
root=Path('outputs/Flightline-Native/fdm')
src=root/'lib/jsbsim'
air=root/'models/aircraft/c170b';air.mkdir(parents=True,exist_ok=True)
shutil.copytree(src/'engine',root/'models/engine',dirs_exist_ok=True)
t=E.parse(src/'aircraft/c172x/c172x.xml'); r=t.getroot();r.set('name','Cessna 170B research approximation')
r.find('fileheader/description').text='C170B dimensional and performance calibration; C172x aerodynamic derivative proxy, not a manufacturer-validated C170 model.'
r.find('metrics/wingspan').text='36.0';r.find('metrics/wingarea').text='175.0'
r.find('mass_balance/emptywt').text='1205.0'
for pm in r.findall('mass_balance/pointmass'):r.find('mass_balance').remove(pm)
pm=E.SubElement(r.find('mass_balance'),'pointmass',name='PAYLOAD');E.SubElement(pm,'weight',unit='LBS').text='743.0'
loc=E.SubElement(pm,'location',unit='IN')
for k,v in [('x','41'),('y','0'),('z','36.5')]:E.SubElement(loc,k).text=v
contacts=r.findall('ground_reactions/contact')
contacts[0].set('name','Tailwheel')
contacts[0].find('location/x').text='220.0';contacts[0].find('location/z').text='9.0'
contacts[0].find('spring_coeff').text='1800';contacts[0].find('max_steer').text='30'
for c in contacts[1:3]:c.find('location/x').text='30.0'
for c in contacts[3:]:r.find('ground_reactions').remove(c)
r.find('propulsion/engine').set('file','continental_c145')
eng=E.parse(src/'engine/eng_io320.xml');eng.getroot().set('name','Continental C145 approximate');eng.find('maxhp').text='145';eng.find('displacement').text='301';eng.find('maxrpm').text='2700';eng.find('bsfc').text='0.40';eng.write(root/'models/engine/continental_c145.xml')
for kine in r.findall('.//kinematic'):
 if kine.get('name')=='fcs/flaps-control':
  s=E.SubElement(kine.find('traverse'),'setting');E.SubElement(s,'position').text='40';E.SubElement(s,'time').text='1'
for a in r.findall('.//aerosurface_scale'):
 if a.get('name')=='fcs/flap-position-normalizer':a.find('domain/max').text='40'
for ax in r.findall('aerodynamics/axis'):
 for f in ax.findall('function'):
  if f.get('name')=='aero/coefficient/CLalpha':ax.remove(f)
 if ax.get('name')=='DRAG':
  for f in ax.findall('function'):
   expr=list(f)[-1];f.remove(expr);p=E.SubElement(f,'product');E.SubElement(p,'value').text='0.85';p.append(expr)
for name,extra in [('CLDf','40.0 0.36'),('CDDf','40.0 0.075'),('Cmadf','40.0 -0.08')]:
 for f in r.findall('.//function'):
  if f.get('name','').endswith('/'+name):
   for td in f.findall('.//tableData'):
    td.text=(td.text or '')+'\n'+extra+'\n'
    if name=='CLDf':td.text='0 0\n10 0.10\n20 0.22\n30 0.30\n40 0.36\n'
for tank in r.findall('propulsion/tank'):
 for field in ('capacity','contents'):tank.find(field).text='126'
t.write(air/'c170b.xml',encoding='utf-8',xml_declaration=True)
# Embedded Python searches only these portable locations.
(root/'python/python312._pth').write_text('python312.zip\n.\n../lib\n..\nimport site\n')

