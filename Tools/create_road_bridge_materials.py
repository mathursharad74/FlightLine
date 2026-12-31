import runpy
from pathlib import Path
r=Path(__file__).resolve().parent
runpy.run_path(str(r/'darken_highway_material.py'))
runpy.run_path(str(r/'create_bridge_material.py'))
