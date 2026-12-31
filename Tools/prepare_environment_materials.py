from pathlib import Path
import runpy
root=Path(__file__).resolve().parent
for name in ['create_runway_light_material.py','create_weather_materials.py','create_vegetation_materials.py','create_terrain_material.py']:
    runpy.run_path(str(root/name),run_name='__main__')
