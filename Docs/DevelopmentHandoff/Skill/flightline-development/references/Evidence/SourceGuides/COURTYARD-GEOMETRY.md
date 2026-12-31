Building roof and courtyard generation
======================================

`generate_scene_geometry.py --buildings PATH` selects an explicit JSON input.
With no argument it prefers `SourceAssets/buildings-corrected.json` when that
file exists, otherwise uses the original `buildings.json`. Neither source is
overwritten. Each building uses `points` for the exterior and optional `holes`
for courtyard rings, with `id` and `height` retained.

Courtyard triangulation uses **mapbox-earcut 2.1.0** plus NumPy. These are asset
generation dependencies only; the executable does not need them. A normal
Python environment can install them with `python -m pip install numpy mapbox-earcut`.
The embedded Python runtime already supplies NumPy. For that runtime, the
CPython 3.12 Windows AMD64 wheel has been extracted to `Tools/dependencies`,
including its license metadata. Wheel SHA256:
`eeea00eeb70873d840290e98471671d02e4ac0536b847b785177a14001e33a95`.

The exterior is wound counterclockwise and courtyards clockwise. The generator
extrudes both ring types, leaving roofs open above each courtyard. Degenerate
roof triangles are removed; area mismatches reject the building and record its
ID in the manifest. HVAC placement rejects courtyard interiors and buildings
whose roofs failed triangulation.

Run `FdmRuntime/python/python.exe Tools/test_building_courtyards.py` from the
project directory. Tests cover both input windings, an enclosed square court,
concave outlines with multiple holes, duplicate vertices, roof area, triangle
interior samples, interior walls, and all courtyard buildings in corrected data.
These are geometry tests; Unreal screenshots still need visual verification.
