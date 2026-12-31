# Boston-centered six-state region

## Coverage and data quality

Include Massachusetts (MA/25), New York (NY/36), Vermont (VT/50), Connecticut (CT/09), Rhode Island (RI/44), New Hampshire (NH/33). Full New York includes Long Island, the Adirondacks, Finger Lakes and western New York. Exact coverage is the union of selected official state polygons including islands. Buffered bounding-box downloads are acquisition aids, never the coverage truth. Record boundary version and simplification. Coarse neighboring terrain is a continuity buffer, not a seventh modeled state.

| Tier | Area | Proposed minimum delivery | Current evidence |
|---|---|---|---|
| A | Boston/Logan, harbor, Charles River and immediate suburbs | Correct airport layout/elevations/building density; curated landmarks; high-resolution local terrain and imagery where rights permit | Approximate airport/buildings; resampled imagery and coarse DEM, not Tier A complete |
| B | Full six states | Continuous source-backed terrain, water/landcover, roads/settlements/airports, regional buildings and vegetation | MA/VT/NH/full NY terrain delivered in15Dec candidate; regional detail, CT/RI expansion and physical VR acceptance remain OPEN |
| C | State boundary buffer | Safe coarse terrain and explicit source coverage | OPEN |

Base terrain target â‰¤30m grid spacing; Boston/airport target â‰¤10m where available. Imagery target â‰¤2m/pixel core and â‰¤10m regional, with actual source GSD and resampling reported. These proposed targets do not imply lidar-level detail or photogrammetry. Existing MA DEM spacing is39.0625m with integer-metre precision; imagery about9.8m/pixel statewide and2.4m/pixel in core tiles. Report both coverage and achieved quality instead of turning poor data into a complete flag.

Use USGS3DEP as an elevation candidate; state GIS and appropriately licensed national imagery/landcover/hydrography for imagery and land classes. Census boundaries delimit states. FAA cycle-tagged data supplies airport/navaid identifiers and aeronautical geometry. OpenStreetMap is an optional road/building source subject to its attribution/database obligations, not automatically interchangeable with state GIS. Do not package screenshots or scrape commercial map tile services as scenery.

## Geodesy and elevation

Use WGS84 geodeticâ†”ECEF with local tangent origins and double-precision authority; Unreal centimetres are a local presentation. Test positions at Boston, Buffalo, Adirondacks and each state corner, high/low elevations and origin shifts. Treat true/magnetic heading and geodetic/geocentric latitude separately. Record EPSG/units and vertical datum per raster. Ellipsoid height, orthometric height, runway survey elevation and sea level are not interchangeable; apply a named geoid model and quantify residual. Use bilinear source sampling only for source comparisons; collision must match the actual rendered triangles at runtime. Preserve holes/NaN and never silently convert missing data to zero.

## Tile and pack manifest

Each pack: schema_version, pack_id, state_codes, boundary_version/hash, dataset_versions, CRS, height_datum/geoid, provenance/licenses, acquisition date, expected/valid/missing area, approximate disk/memory cost, tile list, checksums and build tool version. Each tile: ID, geodetic bounds, ECEF/local origin, neighbors/LOD, source footprints, width/height, native/effective spacing, height min/max/nodata, imagery GSD/date, vector layers, artifact hashes and validation status. Store road bridge/tunnel elevations and airport pavement authority separately from bare earth. Metadata validation precedes download/import and cannot alone prove geographic accuracy.

Publish per-state coverage reports: land area target/covered/nodata, airport source counts, roads/buildings/landcover coverage, resolution distribution, vertical holdout errors and seam maxima. All-state completeness requires every intended land cell either valid data or an explicitly reported blocking gap. Missing specialized airport art is a separate open requirement even when base terrain coverage is complete.

## Routes and holdouts

| Region | Proposed acceptance route / location | Exercises |
|---|---|---|
| MA core | KBOSâ†’KBEDâ†’KORH | Logan layout, dense suburb/city transitions, taxi/approach |
| MA western | KORHâ†’KBAFâ†’North Adams area | hills, river valleys, terrain collision and detail transitions |
| CT / RI | KBOSâ†’KPVDâ†’KBDL | coast/islands, state borders, airport/night weather |
| NH / VT | KBEDâ†’KMHTâ†’Mount Washington areaâ†’KBTV | steep terrain, clouds, border rebasing, lake shore |
| NY east | KBDLâ†’KALBâ†’KJFK | long-distance geodesy, Hudson, city skyline/airport density |
| NY north/west | KALBâ†’KSLKâ†’KROCâ†’KBUF | Adirondacks, long streaming route and whole-state coverage |
| Coastal | Cape/Islandsâ†’Long Island | ocean mask, islands, coastal datum and missing tiles |

Identifiers/routes are planning fixtures, not validated current operational flight plans. Check airport data cycle and route existence before running; do not infer ATC or airspace compliance from a simulator route. Use independent held-out source samples rather than resampling the same mesh and calling it accurate. At least20 holdouts/state and100 seam probes/border are proposed initial sampling minima, followed by full automated adjacency checks; include mountains, coast, airport surfaces and negative/no-data cases.

## Explicit city-scenery scope expansion —15December2026

User now requests all major cities across MA/NY/VT/CT/RI/NH and the province of Quebec. Quebec city/urban scenery is authorized; prior Canada exclusions apply to other provinces and unmodeled rural coverage. Exact acquisition inventory, source heights, footprint coverage, supporting ground/datum and runtime budgets are recorded in WORK-2026-12-15-MAJOR-CITIES.md and SourceAssets/RegionalCities. This request does not by itself establish completed full-province terrain or every building/photogrammetry.

All-town Quebec expansion requires3,000km geodesic chart-domain guard (prior2,000km rejected northern village resets). Native/portable inverse equations retain ellipsoidal WGS84 authority; independent PROJ and compiled solver checks include62.5N/northwestern/eastern Quebec and exact domain boundary acceptance/rejection. Flat presentation and source vertical-datum limitations remain explicit. Settlement-flight-start overrides preserve raw catalogue coordinates and cite inhabited-village sources, avoiding vacant administrative territory centroids.


Town building coverage now queries complete six-state and Quebec administrative polygons. See TOWNS.md and Saved/Validation/AllTowns-20261215/release.json for 15.4million mapped parts, geographic limits, source datums and explicit exclusions. This is not full uninhabited Quebec terrain or exact every real property.
