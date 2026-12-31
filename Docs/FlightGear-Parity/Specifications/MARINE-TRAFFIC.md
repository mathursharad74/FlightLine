# Boston cruise ship and marine traffic

Requested18December2026. Classification: TARGET. Requirements/design only; the current water-release package remains unchanged. This is an independently specified user extension, not a claim that every FlightGear marine feature was reverse engineered.

## Scope and defaults

Interpret “ported at Boston” as a cruise ship docked at Flynn Cruiseport/Black Falcon Terminal. Keep the Boston/Logan hub. Start with one generic modern cruise ship plus at least eight harbor vessels, four moving immediately within the Boston harbor scene. Use ferries, tugs, cargo vessels and recreational craft, rather than repeated identical hulls. Proposed default12active background craft, low6/high32cap; exact budgets are acceptance targets, not existing performance results. Density0 disables background marine traffic but retains the docked landmark. Other regional waterways are eligible only after their own route/water-source checks; this request does not authorize a national scenery expansion.

The cruise ship is a standing simulator scenario landmark. Do not claim it represents today's port schedule or that a particular real ship is currently present. No live AIS, online schedules or runtime downloads. A named/branded cruise ship is not selected: use a generic reference-backed archetype. Provisional art envelope roughly280m length/36m beam; final dimensions, draft, waterline and berth fit require a recorded reference. Do not stretch a small ship mesh to fill the pier.

## Placement and source ledger

MAR-PORT: Massport, [Flynn Cruiseport parking/directions](https://acquia.massport.com/flynn-cruiseport/to-from-flynn-cruiseport/parking-directions), accessed18December2026: terminal at1Black Falcon Avenue, South Boston. This verifies the terminal location/address, not precise berth geometry or present ship occupancy. USER-MARINE: this user's18December2026 request for a docked Boston cruise ship and ships on the water.

Before modeling, identify actual quay/berth endpoints, water-side orientation, fenders and usable mooring envelope using credited public mapping/aerial/port sources. Record source dates, licenses, WGS84 coordinates and uncertainty. Exact berth coordinates/heading and route clearance are TBR until measured; do not invent them from a building centroid. Record each model/texture author, version, license and modifications. Reference photos guide original work; commercial simulator models/screenshots are not reusable assets by default.

## Data and rendering design

Use [ICD-10](INTERFACES.md#icd-10-marine-scenery-and-routes). Prepare route geometry and asset manifests offline; decode immutable data off-thread and apply bounded scene commits. Separate docked landmarks, route followers, visual wake history and visibility/LOD. Use geodetic routes projected through existing world transforms; no Boston-flat-coordinate shortcut for distant lakes. Water height/datum comes from the existing source-backed surface: sea mean height and inland lake height are distinct. Visual ripples currently change shading, not geometry, so floating hulls must not infer physical wave height from normal-map brightness.

Modern cruise art needs a curved hull, proper bow/stern silhouette, coherent deck stack, bridge glazing, railings, orange lifeboats, funnels/masts and restrained PBR wear. Use shared window/balcony atlases and mesh LODs rather than thousands of independent window actors/lights. Proposed near4K ship texture atlas with full mips and filtered normal/roughness; lower mips/LODs at distance. No high-frequency glitter, hard disappearances, holes, excessive box-shaped hulls or unlicensed logos. Inspect underside/waterline occlusion as well as aerial views.

Route speeds are scenario design parameters, not legal navigation advice or current port restrictions. Proposed harbor cargo/tug4–10kt and ferry8–18kt, reduced near berths/turns; refine against reference classes and route clearance. Advance by arc length with smooth heading, bounded acceleration/deceleration and reference-backed turn radius. Use deterministic yielding/holding and hull footprints; reject invalid routes instead of grounding or teleporting. Persist route ID/progress/speed/seed across streaming; recycle beyond the visible range with hysteresis. A moored cruise ship stays at its berth with no propulsion wake; optional subtle sway must remain inside the mooring envelope and never penetrate the quay.

Wakes trail recent vessel positions through curves, scale with speed and fade after stopping. Use bounded ribbons/instances, mipmapped soft textures, depth testing and deliberate surface clearance. Prevent coast/pier/land intersections and overlapping coplanar sheets. Proposed wake history30seconds/256samples per active vessel; no accumulating actors/particles. Keep per-vessel lighting bounded; use reference-correct red port/green starboard/white stern/mast/deck layout for the selected vessel type, with restrained bloom/LOD. Record light configuration rather than claiming certified navigation compliance.

The current water material reflects a filtered environment sky and scene sun. It does not reflect ships or other scene objects. Adding hulls does not change that fact. MARINE-12 tracks local vessel reflections separately as optional work; do not silently enable costly/noisy reflection paths or ship fixed screen-space mirror decals to imply it is solved.

## Performance and lifecycle targets

Preserve aircraft physics, radar/enemy/guns-only scenario, controls, calibration, weather, offline policy and regional geography. Marine traffic has its own entity/state ownership and never becomes an enemy contact or steals pilot input. Pause/focus/Link-loss policy freezes route progress, wake evolution and optional hull motion. Explicit resume continues without a time jump. Reset clears previous-generation entities/wakes exactly once. Save optional traffic seed/progress with schema/version; incompatible or missing data disables the affected vessel with a bounded diagnostic, not a flight-start failure.

Proposed default scene target: marine game-thread p95<=0.5ms, no single marine commit>2ms, bounded active32background craft plus one docked ship, bounded wake samples and monotonically stable memory over30minutes. Use screen-size LOD, distance culling and batched updates; retain natural silhouettes at altitude and avoid all ships popping at one threshold. Compare normal moving harbor flight with marine off/on at the same package/settings/weather/input route: desktop median/p95 ratios<=1.05, p99<=1.10, no new warmed50ms stall, and sampled held-refresh rate<=0.5% when sufficient DXGI counters exist. Keep startup spikes separate and record adaptive building/ship counts so density retreat cannot conceal missing scenery. VR uses the existing negotiated headset timing targets; desktop FPS cannot pass physical Quest acceptance. If capacity is exceeded, reduce optional distant vessels/wakes first while retaining the docked cruise ship and core shoreline.

## Requirement-specific contracts

## MARINE-01

**Docked Boston cruise ship — REQUIRED, OPEN.** At least one recognizable modern cruise ship is moored at a verified Flynn Cruiseport berth in the default Boston scene, visible during a normal Logan departure without searching far offshore.

Individual failure/boundary fixture: Cruise ship loads at the measured berth, with waterline/heading/clearance checks and no active cruise-ship wake.

## MARINE-02

**Berth geography and scale — REQUIRED, OPEN.** Use source-recorded WGS84 berth endpoints, orientation and vessel dimensions; the hull stays afloat beside the quay without intersecting land, piers, buildings or another ship.

Individual failure/boundary fixture: Reject a reversed berth, unavailable water height, land-overlapping hull or vessel exceeding its usable berth length.

## MARINE-03

**Cruise and vessel visual models — REQUIRED, OPEN.** Render curved hulls/bows/sterns, coherent decks/bridge/funnels, lifeboats, windows, surface materials and night appearance from credited references and compatible assets; inspect close and aerial LODs.

Individual failure/boundary fixture: Inspect both sides, bow, stern and elevated views for angular silhouettes, holes, aliasing, inverted normals, opaque windows and material/LOD discontinuities.

## MARINE-04

**Visible harbor traffic mix — REQUIRED, OPEN.** Default Boston harbor includes at least eight additional civilian vessels with at least four moving at startup; include ferry, tug, cargo and recreational archetypes in plausible water locations.

Individual failure/boundary fixture: Check initial counts/classes and visibility from Logan and harbor viewpoints; density0 preserves only the docked cruise landmark.

## MARINE-05

**Water-valid marine routes — REQUIRED, OPEN.** Moving vessels follow versioned offline water routes with verified channel/bridge/shore clearance and source-backed operating areas; no routes cross islands, quays, runways or nonnavigable polygons.

Individual failure/boundary fixture: Inject a land-crossing segment, missing height, narrow passage or insufficient bridge clearance; reject/hold the route instead of snapping or sailing through geometry.

## MARINE-06

**Continuous vessel motion and separation — REQUIRED, OPEN.** Vessels follow arc-length routes with bounded speed, acceleration and turn rate; yield/hold maintains hull clearance; offscreen streaming and route cycling never visibly teleport or reset heading.

Individual failure/boundary fixture: Track60seconds of position/heading/waterline and test crossing paths, head-on approach, loop seams, spawn conflicts and streaming reentry.

## MARINE-07

**Wakes and water contact — REQUIRED, OPEN.** Moving vessels generate coherent speed-dependent stern/bow wakes that follow recent paths, fade smoothly and remain above the correct local water surface; docked/stopped craft have no persistent propulsion wake.

Individual failure/boundary fixture: Stop/turn/pause/despawn a vessel and inspect wake history, clipping, shoreline intersections, duplicate transparent layers and shimmering in consecutive frames.

## MARINE-08

**Vessel and port night lighting — REQUIRED, OPEN.** Vessel-type reference-backed port/starboard/stern/mast/deck lighting and terminal illumination remain legible at night with bounded emissive intensity and distance LOD.

Individual failure/boundary fixture: Inspect both sides and fore/aft at dusk/night, verify red/green orientation, no swapped lights, runaway bloom or one point light per window.

## MARINE-09

**Offline lifecycle and reproducibility — REQUIRED, OPEN.** Ships/routes/assets run entirely offline with seeded traffic state, independent entity IDs and versioned data; flight pause freezes ships/wakes and streaming preserves state without changing aircraft, combat or joystick authority.

Individual failure/boundary fixture: Run with network blocked; pause/resume/reset/exit and focus/Link loss; verify stable ship pose/clock, cleared stale wakes and unchanged aircraft/control/session state.

## MARINE-10

**Marine rendering and frame budgets — REQUIRED, OPEN.** Use bounded active sets, shared materials/instancing and screen-size LOD; retain current desktop/VR pacing and scenery, measuring real moving flight through Boston harbor with marine traffic.

Individual failure/boundary fixture: Compare same build/data/weather/camera/control route with marine traffic off/on; record CPU/GPU/DXGI/memory, density counts, worst uploads and visible LOD transitions.

## MARINE-11

**Marine acceptance evidence — REQUIRED, OPEN.** Tie native logic, route/asset audits, actual rendered dock/traffic/wake/day/night/low/high-angle captures, moving-flight timing and USB ownership checks to the exact package and data identities before claiming implementation complete.

Individual failure/boundary fixture: A missing ship, static supposed-moving vessel, airborne/grounded hull, bad wake, visual defect or performance regression remains a failing fixture; screenshots alone cannot pass motion or headset acceptance.

## MARINE-12

**Stable vessel water reflections — OPTIONAL, OPEN.** Optional later enhancement: render spatially registered vessel reflections on water with documented coverage/fallback and independent desktop/Quest performance and shimmer validation; do not label environment-only reflections as vessel reflections.

Individual failure/boundary fixture: Check moving/moored hull reflection registration under camera motion, both sides of canopy, occlusion and sun/night conditions; keep this requirement OPEN when only sky/sun reflections exist.

## Completion evidence

Follow [V-MARINE](VERIFICATION.md#v-marine). Store exact binary/container/route/model hashes, source manifest, settings, vessel IDs/counts, simulated time, measured poses/speeds and screenshots/video frames. Validate a docked cruise ship from Logan departure, close bow/stern/both sides and aerial passes, moving traffic/wake turns, stopped/paused/resumed state, no-land/bridge clearance, night lights and loading/LOD continuity. Include at least60seconds of actual vessel motion and a matched120second Boston flight, plus30minute leak/route continuity soak. Native fixtures and image existence are not visual approval. Physical Quest comfort, tracking and joystick workflow need their own fresh evidence when VR acceptance is claimed. Each failing case stays OPEN; do not call this extension implemented until the actual package meets its required criteria.
