"""Legacy entry point: preserve textured, mipmapped asphalt on regeneration."""
import runpy
from pathlib import Path
runpy.run_path(str(Path(__file__).resolve().parent/"create_textured_surfaces.py"))
