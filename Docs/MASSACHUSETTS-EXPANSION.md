# Massachusetts environment expansion — 25 October 2026

Integration and packaged visual validation are in progress. Read VALIDATION.md for the newest evidence; source edits after a package are not automatically present in that executable.

The offline package contains 300 elevation tiles, 300 encoding-version-2 land-cover tiles and 300 aerial-image outputs. Elevation samples are spaced39.0625m apart, preserving integer-metre source precision and NaN for missing data. Eight independent source holdouts and536 tile seams were checked. Photography is resampled2023 MassGIS imagery, roughly9.8m/pixel statewide and2.4m/pixel in four core Boston/Logan tiles, with explicit gaps. This is not statewide photogrammetry or native lidar resolution. The inherited equirectangular coordinates introduce geographic distortion.

Measured terrain triangles now supply ground height to the aircraft and scenery callbacks. City/airport groups use approximate common height anchors, so individual foundations/runway grade still need visual review. Ocean is a mean-zero visual surface without tides or bathymetry. Detailed statewide building models are incomplete.

Moving vehicles follow eligible MassGIS/MassDOT road polylines, remain near the aircraft, slow behind same-route traffic and respect normal pause/focus behavior. Unknown one-way direction, bridges and tunnels are excluded. The30-second packaged terrain-aware test showed150 simulated/148 rendered cars and real movement. A road-level capture exposed blurred aerial imagery; terrain-following asphalt ribbons are being added using approximate widths. Junction logic, signals and surveyed road edges remain incomplete.

Vegetation uses categorical source masks plus water, road, building and runway exclusions, finite measured ground and bounded instancing/LOD. A streaming-metadata defect was fixed and covered by an actual mesh regression. Forest visibility is still under validation; absence of trees near Logan alone is not sufficient evidence.

Runway lights use FAA white/yellow/red/green rules, instanced geometry and historic approximate Logan geometry. Three packaged night views show the expected color patterns after the material fix. Full current approach systems and surveyed thresholds are unverified.

Offline weather controls wind FROM/speed, extra gust, seeded Dryden turbulence, temperature, QNH, visibility, rain, snow and clouds. JSBSim physics checks and real UDP integration pass. Windshield rain is visually confirmed; exterior precipitation exposure and cloud coverage need further validation. Rain/snow do not implement icing, contaminated-runway braking or aerodynamic accumulation. Sound is original procedural synthesis driven by RPM/airspeed/rain, not a real O-300 recording.

Data preparation/staging tools preserve metadata, coverage, source URLs and checksums under SourceAssets/Massachusetts and SceneryRuntime/Massachusetts. No Bing/Google map imagery is copied. Runtime needs no internet service.
