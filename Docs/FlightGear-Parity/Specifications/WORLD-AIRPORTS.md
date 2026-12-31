# Regional scenery and airport specifications

Refines WORLD-01..12 and AIRPORT-01..08; use REGION.md for source candidates and route locations. No new regional coverage is claimed by this specification.

## WA-COVERAGE: exact extent and quality accounting

Coverage is the union of official polygons for MA25,NY36,VT50,CT09,RI44,NH33,including islands. Use a versioned high-enough-resolution boundary source; generalized coastlines have reported uncertainty. A tile intersecting a state is required only over the intersection, not its whole bounding box. Full New York includes western/northern regions and Long Island. Calculate covered/missing land area against source-valid footprints, not tile counts. Every uncovered intended cell is an open gap; oceans are not counted as missing land.

Pack validation separates completeness from quality: a coarse raster may cover100% while failing target resolution. Baseline targets: effective base DEM spacing≤30m; Boston/airport≤10m where data permits; core imagery≤2m/pixel, regional≤10m/pixel. Report native and effective resolution, acquisition date,resampling and measured vertical uncertainty. The existing39.0625m MA DEM does not meet a≤30m target simply because it was interpolated onto a finer grid.

Tier A Boston/Logan has curated geography/airport structures and reviewed building density; Tier B all six states has source-backed continuous regional scenery; border buffer is coarse continuity only. Airports and landmarks have separate quality records, so full terrain cannot imply detailed terminals. No arbitrary building overpopulation to imitate density. Preserve footprint holes,known height units and source dates.

## WA-DATA: schemas and conversion

Pack fields: schema_version,id,source versions/hashes/licenses,states/boundary hash,coordinate and height datum/geoid,coverage polygons,quality tier,tiles/artifacts,build tool version and cost estimate. Tile fields: ID,geodetic bounds,source-valid footprint,datum,dimensions,native/effective spacing,nodata encoding,min/max elevation,imagery GSD/date,LOD/neighbor IDs,airport/vector layers and artifact hashes. Reject duplicates,impossible bounds,unknown units,broken hashes or missing required layers before installation.

Convert source coordinates into ECEF/geodetic authority with explicit geoid step. Terrain height arrays retain validity masks; shoreline polygons cannot mask interior islands by bounding box. Building/road/landcover exclusions are rasterized at declared resolution with conservative margins; do not infer categorical classes by averaging class numbers. Store bridge/tunnel/overpass levels separately from bare-earth elevation. Keep water normal/elevation source and tide simplification explicit.

Validation: geodesy roundtrip≤1cm across region in double precision; rendered/source height comparison combines resampling and known source error, never claims survey precision. Converted seam difference≤0.25m at shared valid samples target. Physics-to-rendered-surface mismatch≤0.1m at queried triangles target. Verify independent holdouts,all tile adjacencies and cross-state boundaries; at least20holdouts/state initialize coverage, not replace full seam checks.

## WA-STREAM: tile lifecycle and budgets

States: ABSENT,REQUESTED,DECODING,PREPARED,COMMITTING,ACTIVE,RETIRING,FAILED. Request key includes pack,tile,LOD,origin_generation and scenario_generation. Workers may decode/sample/build immutable buffers only. Main thread validates current generation and dependencies before creating UObjects/physics. Cancellation discards results without applying stale coordinates. Retain active collision until replacement collision is committed; visual and collision generations must agree.

Priority: current/near-future flight footprint and airport collision → near visual tiles → distant detail. Predict forward position from ground velocity and5s horizon; aircraft-dependent radius TBR via memory/performance measurements. Limit per-frame scene commit to2ms target and individual work chunks to prevent one large mesh blowup; if budget missed, log tile and elapsed work. Keep a coarse resident fallback with valid collision. Failure shows tile quality/no-data status, not a misleading sea-level plane.

Origin rebase is an atomic render mapping change keyed by generation. No physical jump,trigger replay or AI velocity change. Test sustained motion at state borders and longitudes far from Boston. Eviction uses a documented memory budget with pinned near collision/airport dependencies; cache growth must remain bounded over60min. Install/update pack via staged files,hash validation and atomic manifest selection; rollback retains previous active pack.

## WA-AIRPORT: geometry and operations

Record airport/runway identifier,source cycle,status,threshold coordinates/elevations/displacement,heading reference,length/width,surface,slope,taxi/parking graph and lighting configuration. Convert length/elevation units once. Runtime runway grade comes from airport authority where surveyed, not a globally flattened city anchor. Ground queries distinguish pavement from terrain. A start position selects specific parking/runway station and aircraft gear geometry; resolve centerline/heading and CG clearance before readiness.

Lighting is facility-specific: don't place approach arrays or PAPI where unverified. Fixtures carry station/lateral offset,aim,color by viewer direction,intensity mode and source. Runway lights must not be reversed after heading conversion. Text/markings retain correct runway number/date; magnetic drift and source-cycle mismatch are reported.

Taxi graph edges carry pavement width,direction,hold-short/runway crossing,parking compatibility and elevation. Ground AI/services reserve runway crossings; conflicts require hold/replan. Chocks,parking brake,refuel and pushback are scenario actions tied to physical/system state; refuel changes tank mass. Ground services absent for a facility are labeled unavailable.

Boston acceptance compares terminal count/footprints/tower/runway network/harbor against dated authoritative inputs. Additional detailed hubs use explicit authored tiers. Every airport class—paved,grass,private,heli/seaplane where supported—gets capability-limited start/approach/contact tests; unsupported facilities remain in inventory but not falsely flyable in an incompatible aircraft.

## Regional building palette amendment —18December2026

Facade colors shall vary deterministically by persistent building identity and existing material/height/footprint class: warm brick, pale masonry, muted residential siding and blue/green/bronze glass. Roofs use an independent stable charcoal/slate/brown/terracotta palette. Shared instance and polygon rendering paths must retain the same facade/roof selection across tile reloads and level-of-detail changes. Preserve existing texture, roughness, geometry, source footprint/height, courtyard holes, density budgets and bounded off-thread preparation; introduce no additional per-building material objects or draw calls. Palettes are plausible original appearance, not surveyed per-address source colors. Verify matched Boston skyline and residential-town actual package views and moving-flight frame times before release.

## Coastal appearance amendment —18December2026

Use independently stored coverage channels from mapped beach/dune/rock classes, preserving unknown classes, natural wetlands, urban waterfronts, source heights/nodata, physical terrain and independent water masks. Current first increment uses historical MassGIS/MassDEP2005 classesWETCODE3/17(beach),6/19(dune),10(rocky intertidal) in Massachusetts; one null source geometry remains a reported gap. Textures shall be original or licensed, matte, mipmapped and stable under camera motion/pause; damp bands are visual mean-water proximity, not tidal hydrodynamics. Rounded irregular decorative rocks shall remain inside mapped rock polygons and on valid currently visible rendered land adjacent to water (height>=0.15m), capped by range/count and bounded preparation/commit slices; no claimed surveyed boulder coordinates/heights. Verify actual beach/headland/urban-waterfront views, consecutive paused frames, preserved elevations and moving flight performance before publishing code/assets/data together. Remaining regional coasts retain existing appearance pending classified coverage.

Do not invent protruding offshore rock-top heights over mean-water pixels from a two-dimensional habitat classification. Decorative shoreline outcrops must remain grounded; remote-camera QA must keep the scene-streaming origin at the capture location throughout the test.

Latest user correction: ignore rocks and pebbles. Decorative geometry/loading/placement is removed; rock work above is deferred. Current acceptance is beach/dune albedo, mipmapped diffuse detail and damp edges only. Runtime G8 channel encodes0absent/128dry/255damp from immutable source channels, reducing mask storage/upload4x. Existing steep-terrain rock shading is retained; no new3Drocks are drawn.

Shoreline edge sampling: preserve mapped vectors and real corners, rasterize sea coverage at4096and area-filter to2048; retain2048near-view masks,1024midrange,512far. Use static linear coverage with the existing opaque clip, not stochastic/dithered translucency. Original inland lake masks, measured heights/nodata and geometry remain unchanged. Compare analytical contour error plus narrow man-made structures and actual shoreline frames; source-generalized lines and separate coarse regional fallback layers remain stated limits.

Distance-field refinement: seed from4096 area coverage, store2048 vector signed distance in the narrow edge band;85/255 represents the unchanged mapped boundary and matches both existing masked-material cutoff and HeightAt. Preserve area coverage for subpixel isolated features. Bilinear reconstruction reduces staircase contours without source-polygon smoothing, additional materials or temporal dithering. The scaled analytical curve/pier fixture is a reconstruction test, not a surveyed real-world accuracy measurement.
