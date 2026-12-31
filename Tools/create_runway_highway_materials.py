import unreal as u
import runpy
from pathlib import Path
runpy.run_path(str(Path(__file__).resolve().parent/"create_textured_surfaces.py"))
runway=u.load_asset("/Game/Flightline/Materials/M_RunwayAsphalt")
for i in range(6):
 mesh=u.load_asset('/Game/Flightline/Geometry/Runway_'+str(i))
 if not mesh:raise RuntimeError('Missing runway '+str(i))
 mesh.set_material(0,runway);assert u.EditorAssetLibrary.save_loaded_asset(mesh,False)
u.log('DARK_RUNWAYS_SAVED: six runway meshes, markings preserved; rough highway material')
