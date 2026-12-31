# Northeast terrain

Offline terrain covers Massachusetts, Vermont, New Hampshire and all New York, including western NY and Long Island. Start in Boston as before. Press **F7** with the game focused to cycle paused starts: Boston, Greylock/Berkshires, Washington/White Mountains, Mansfield/Green Mountains, Marcy/Adirondacks, Catskills, Buffalo. Press **P** to fly after a jump. Joystick throttle pickup and trigger safeguards reset with each jump. Mouse/head look, Space VR recenter, Q/A desktop zoom and exit controls are retained.

Base elevations: public-domain USGS3DEP1arcsecond bare-earth DEM, approximately23-31m grid spacing. Heights retain recorded NAVD88 orthometric metres. Far meshes use coarser LODs; native data is retained for close flight. This is source-backed regional terrain, not survey reconstruction of every rock, overhang, structure or runway. Geographic display uses WGS84 ellipsoidal azimuthal-equidistant projection with orthometric Z; curved-Earth/geoid rendering remains open.

MA retains its existing MassGIS2023 aerial coverage. Other states use original height/slope colors. Detailed cities, airports, roads and vegetation outside existing MA data are not implied by terrain coverage. Coastline classification is generalized Census2025 outside MA, with finer existing municipal shoreline in MA. Features below source resolution can be omitted. Sea is a separate stable visual mean-level surface; source nodata never becomes invented land elevation.

All runtime data streams from local disk: no internet needed during play. `-FlightlineLegacyTerrain` selects the previous MA terrain implementation for comparison. Source manifests/hashes: SceneryRuntime/Northeast. Developer validation: Saved/Validation/Northeast-20261215. Read CREDITS.txt for complete source attribution. USGS source: https://data.usgs.gov/datacatalog/data/USGS:35f9c4d4-b113-4c8d-8691-47c428c29a5b

## Mountain and stadium names

F8 toggles offline landmark names (on by default). Named summits/hills and stadium locations use GeoNames CC BY 4.0 coordinates, with native USGS elevation anchors. Ten visible labels maximum; mountains within40km and stadiums within20km, with overlap/frustum and available-terrain culling. World text is depth tested against cockpit/scenery, faces the camera and uses distance-field font edges. Catalog coverage/naming is source dependent, not a guarantee of every current stadium or detailed stadium architecture. Physical headset legibility remains to be reviewed.

## Continuous roads and bridges

Mapped MA highways retain short connectors and follow slopes continuously. Elevated bridge decks, approaches, barriers and piers include original Zakim cable towers and Tobin truss/deck structures. Alignment comes from MassDOT; most elevations/widths are inferred visual reconstructions and are not survey-grade. Tunnels remain omitted as surface roads. Bridge objects have no added collision, and detailed roads outside MA remain unfinished.

## Relief, shorelines and asphalt

High-relief tiles now retain detail according to measured summit loss at native-grid quadrant maxima, including distant peaks. Native USGS heights and source files remain unchanged; no vertical exaggeration. This protects tested summit samples, not a survey accuracy guarantee for every point.

MA coasts and selected coastal rivers now use fine vector coverage instead of coarse DEM cell edges; real docks and artificial corners remain. Low coastal visual land clears the sea with an18cm apron; flight-physics DEM stays unchanged. Inland lake colors retain actual terrain height. Outside MA the Census coastline is generalized.

Highways and runways have original matte aggregate/mottle textures at physical scale, averaged distance mips and broad runway rubber wear. No animated fine normal maps were added. Physical headset comfort should still be checked.
