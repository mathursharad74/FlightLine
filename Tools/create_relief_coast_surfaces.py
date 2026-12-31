import runpy
from pathlib import Path
p=Path(__file__).resolve().parent
runpy.run_path(str(p/'create_textured_surfaces.py'))
runpy.run_path(str(p/'create_regional_terrain_material.py'))
