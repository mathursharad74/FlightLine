# Requirement and acceptance matrix

163 required criteria: original 143 plus 20 Quest 3S USB Link VR requirements added 13 December 2026. Existing implementation statuses remain unchanged; all VR rows are OPEN. Numerical thresholds are proposed Flightline targets, not vendor guarantees.

Statuses: OPEN -> IMPLEMENTED -> CHECKED; PARTIAL and BLOCKED record incomplete work. CHECKED needs fresh package-linked evidence. Sources are in SOURCES.md. VR is a user-requested extension, not a claim about FlightGear feature support.

## PLATFORM

| ID | Requirement | Observable acceptance | Milestone |
|---|---|---|---|
| PLATFORM-01 | Reproducible Windows package | Build from recorded engine/toolchain, launch inner executable outside project cwd without editor/system Python | M0 |
| PLATFORM-02 | Offline operation | Disable network adapters; spawn, fly, reset, weather and exit succeed with installed scenery | M0 |
| PLATFORM-03 | Visible runtime health | Show paused/running/solver unavailable/input disconnected distinctly; retry restores a paused valid state | M0 |
| PLATFORM-04 | Settings persistence | Save and restore aircraft, airport, input profiles, graphics and audio; invalid settings fall back with explanation | M0 |
| PLATFORM-05 | Launch configuration | Versioned scenario file and command-line overrides resolve deterministically and are shown in diagnostics | M0 |
| PLATFORM-06 | Package rollback | Keep last accepted package until replacement passes; verify source/package hashes and no missing runtime dependencies | M0 |
| PLATFORM-07 | Clean lifecycle | Exit/restart 20 times without orphan backend, locked device or growing ports/process count | M0 |
| PLATFORM-08 | Licenses and credits | Every shipped component and asset resolves to source/version/license; incompatible reuse blocks distribution | M0 |

## INPUT

| ID | Requirement | Observable acceptance | Milestone |
|---|---|---|---|
| INPUT-01 | Normalized control actions | Keyboard, mouse, stick, pedals and gamepad route through one action layer with documented signs | M1 |
| INPUT-02 | Device setup | Enumerate devices by stable identity and show live axes/buttons without requiring flight to start | M1 |
| INPUT-03 | Calibration and inversion | Persist per-device centers/endpoints/deadzones/curves and verify full travel; startup never silently calibrates held axes | M1 |
| INPUT-04 | Hotplug and focus | Disconnect pauses and clears controls; reconnect consumes held buttons; focus loss returns cursor and requires resume | M1 |
| INPUT-05 | Throttle pickup | Reconnected/mismatched lever does not replace trim throttle until deliberate movement/pickup | M1 |
| INPUT-06 | Assignable bindings | Detect collisions, permit reset/import/export and handle multiple simultaneous devices | M1 |
| INPUT-07 | Touchpad and access | Button-free mouse look, keyboard look and visible Fly/Pause/Exit work without held RMB | M1 |
| INPUT-08 | Input latency | Proposed warmed input-to-command p95 below 30ms, no device API blocks game thread; distinguish physical and synthetic tests | M1 |

## FDM

| ID | Requirement | Observable acceptance | Milestone |
|---|---|---|---|
| FDM-01 | Authoritative six-DOF state | One fixed-step solver owns pose/velocities; render interpolation and camera do not inject forces | M2 |
| FDM-02 | Coordinate and time contract | Test ECEF/geodetic/local axes and radians/degrees/metres/feet/knots with round trips and named signs | M2 |
| FDM-03 | Mass CG and inertia | Fuel/payload changes update mass and inertia; compare source conditions at matching configuration | M2 |
| FDM-04 | Trim envelope | Record residual forces/moments for climb/cruise/approach at multiple altitude/weight points; report unsupported trims | M2 |
| FDM-05 | Control responses | Compare roll/pitch/yaw pulses and recovery to compatible public reference traces with stated tolerances | M2 |
| FDM-06 | Energy and propulsion | Idle/military/augmentation thrust and energy trends match model tables at specified altitude/Mach and temperature | M2 |
| FDM-07 | High-lift and speedbrakes | Measured actuator positions drive forces; opposite roll inputs do not invent signed symmetric drag | M2 |
| FDM-08 | Ground contact | Taxi, brake, turn, slope, gear compression and takeoff/landing transition preserve surface continuity | M2 |
| FDM-09 | Atmosphere and wind | Compute airspeed from air-relative velocity, true wind-FROM conversion, density and gust/turbulence with reproducible seeds | M2 |
| FDM-10 | Envelope limits | Document stalls/departures/overspeed/G/gear limits and protect against nonfinite integration; no exact-replica claim without data | M2 |
| FDM-11 | Backend recovery | Reject stale/wrong-reset/wrong-sender/nonfinite packets; retry one owned backend without teleport from stale state | M2 |
| FDM-12 | Solver determinism | Replay same initial state/input/weather seed and compare numeric state with declared integration tolerance | M2 |

## SYSTEMS

| ID | Requirement | Observable acceptance | Milestone |
|---|---|---|---|
| SYSTEMS-01 | Aircraft capability schema | Every selectable aircraft declares supported engines, systems, avionics and controls; no decorative feature implied functional | M3 |
| SYSTEMS-02 | Cold start and shutdown | Battery/power/fuel/starter/ignition sequence produces causal engine startup and shutdown | M3 |
| SYSTEMS-03 | Fuel system | Tank selection, pump/valve state, burn, imbalance and starvation affect propulsion consistently | M3 |
| SYSTEMS-04 | Electrical distribution | Generator/battery/buses/circuit breakers power dependent instruments; failures propagate to expected consumers | M3 |
| SYSTEMS-05 | Hydraulics and controls | Gear/brake/control actuation responds to pressure, locks and alternate procedures appropriate to aircraft | M3 |
| SYSTEMS-06 | Environmental systems | Cabin pressure/oxygen/heat/defog behavior tied to altitude/power where aircraft supports it | M3 |
| SYSTEMS-07 | Fault injection | Reproducible engine, sensor, bus and actuator faults have clear controls, warnings and recovery/reset behavior | M3 |
| SYSTEMS-08 | Checklist interaction | Clickable checklist steps correspond to actual system state; autostart is separate assist mode with disclosed actions | M3 |

## COCKPIT

| ID | Requirement | Observable acceptance | Milestone |
|---|---|---|---|
| COCKPIT-01 | Known aircraft variant | Choose a reference block/year/configuration; keep layout, controls and FDM differences explicit | M3 |
| COCKPIT-02 | Reference geometry | Measure reference proportions for panel/HUD/seat/sills/side controls; compare matched driver-eye images | M3 |
| COCKPIT-03 | Continuous interior | No unintended exterior holes or clipping at all allowed head translations and rotations; true canopy openings remain transparent | M3 |
| COCKPIT-04 | Rounded physical forms | Authored fillets, normals, tangents, seals and joined surfaces reproduce silhouettes without anisotropic primitive distortion | M3 |
| COCKPIT-05 | Functional interaction | Hover labels, click/drag/scroll controls change real properties and reflect actual state; label decorative controls in documentation | M3 |
| COCKPIT-06 | Instrument fidelity | IAS/TAS/Mach, altitude/QNH, VSI, heading/variation, fuel and engine units match solver and power/failure state | M3 |
| COCKPIT-07 | Glass and sunlight | Glare/reflections change with sun/view; keep dial and HUD contrast usable; test direct/edge/away sun | M3 |
| COCKPIT-08 | Night cockpit | Dimmable instruments/panel lighting independent of exterior lighting with no emissive fallback artifacts | M3 |
| COCKPIT-09 | Mirrors and views | Correct rear/side views and external/chase/free views; camera never steers aircraft | M3 |
| COCKPIT-10 | Render QA | 19 or more selected front/side/rear/roof/floor/lean poses plus motion; inspect real packaged pixels, not screenshot-exists flags | M3 |

## AVIONICS

| ID | Requirement | Observable acceptance | Milestone |
|---|---|---|---|
| AVIONICS-01 | Navigation database | Cycle-tag airports, fixes, VOR/DME/NDB/ILS/TACAN and frequencies with source/datum provenance | M4 |
| AVIONICS-02 | Radio tuning | Active/standby tune and swap, channel steps and ident correspond to station database | M4 |
| AVIONICS-03 | VOR and DME | Bearing/course/CDI TO-FROM and slant distance pass synthetic geometric fixtures and distance tests | M4 |
| AVIONICS-04 | ILS approach | Localizer/glideslope capture, deviations and flags track runway geometry and receiver validity | M4 |
| AVIONICS-05 | ADF and compass | Relative/absolute bearings, variation and supported modeled errors distinguish true and magnetic headings | M4 |
| AVIONICS-06 | GPS route navigation | Direct-to, sequenced legs, cross-track/desired track and distance/ETA update on real flight state | M4 |
| AVIONICS-07 | Transponder and warnings | Code/mode/ident state and supported proximity/terrain alerts behave consistently and can fail with power | M4 |
| AVIONICS-08 | Flight plan UI | Search origin/destination/fixes, edit route/altitude and persist route; reject missing fixes visibly | M4 |

## AUTOPILOT

| ID | Requirement | Observable acceptance | Milestone |
|---|---|---|---|
| AUTOPILOT-01 | Flight director and mode state | Clearly show armed/active/captured/reversion modes and references | M4 |
| AUTOPILOT-02 | Attitude and heading hold | Capture targets without runaway controls; test wrap at 359 to 0 degrees | M4 |
| AUTOPILOT-03 | Altitude and vertical speed | Capture/hold/climb with source-compatible limits and anti-windup; no direct pose writes | M4 |
| AUTOPILOT-04 | Navigation and approach coupling | Intercept route/LOC/GS using receiver validity; loss of guidance reverts visibly | M4 |
| AUTOPILOT-05 | Autothrottle and energy | Supported speed hold commands propulsion, honors limits and disconnects explicitly | M4 |
| AUTOPILOT-06 | Manual override | Pilot input, disconnect button, faults and incompatible modes cannot leave hidden authority | M4 |
| AUTOPILOT-07 | Aircraft compatibility | Generic assist is labeled separately from aircraft-specific autopilot capability | M4 |
| AUTOPILOT-08 | Envelope acceptance | Step/disturbance and saturation/recovery tests at recorded altitude, speed and weight | M4 |

## WORLD

| ID | Requirement | Observable acceptance | Milestone |
|---|---|---|---|
| WORLD-01 | Six-state coverage | Use official polygons for MA NY VT CT RI NH; inventory all land and islands, not only city corridors | M1 |
| WORLD-02 | Earth model | WGS84/ECEF/local-tangent transforms with origin rebasing; no Boston flat projection stretched across New York | M1 |
| WORLD-03 | Vertical datum | Record ellipsoid/orthometric datum/geoid conversion and units per source; holdout checks before runtime import | M1 |
| WORLD-04 | Terrain resolution | Proposed base DEM at most 30m spacing and airport/Boston core at most 10m where available; disclose missing finer sources | M1 |
| WORLD-05 | Seams and LOD | Adjacent tile heights agree within 0.25m after conversion and no cracks during LOD/rebase transitions | M1 |
| WORLD-06 | Imagery | Capture acquisition date/resolution/license; regional base and Boston detail are separate quality tiers | M1 |
| WORLD-07 | Water and coast | Water masks, rivers/lakes/islands and bridges do not turn into opaque cliffs or fill courtyards | M1 |
| WORLD-08 | Buildings and landmarks | Footprints/heights/holes/source dates accurate before facade detail; Boston density and Logan terminal counts reviewed | M1 |
| WORLD-09 | Vegetation and season | Landcover-driven species/density/LOD with road/runway/water/building exclusions and seasonal changes | M1 |
| WORLD-10 | Collision alignment | Physics uses rendered terrain and runways with max proposed 0.1m local mismatch; preserve real datum uncertainty | M1 |
| WORLD-11 | Coverage failures | Missing/corrupt tiles use explicit safe coarse fallback and diagnostics rather than silently flat terrain | M1 |
| WORLD-12 | Storage and streaming | Per-tile checksums, manifests, selective offline packs, bounded cache and versioned data update/rollback | M1 |

## AIRPORT

| ID | Requirement | Observable acceptance | Milestone |
|---|---|---|---|
| AIRPORT-01 | Airport inventory | Import all in-scope facilities and identifiers from a fixed cycle; classify closed/private/heli/seaplane fields | M2 |
| AIRPORT-02 | Runway geometry | Thresholds, displaced thresholds, headings, lengths, elevations, slopes and surfaces match source with stated uncertainty | M2 |
| AIRPORT-03 | Taxiways and markings | Connected pavement, signs, hold-short lines and parking; taxi route does not cross grass unintentionally | M2 |
| AIRPORT-04 | Airport buildings | Boston Logan terminals, tower and hangars use verified footprints/heights without random excessive density | M2 |
| AIRPORT-05 | Lighting systems | Per-runway edge/end/threshold/centerline/approach/PAPI configuration and viewing colors use recorded airport data | M2 |
| AIRPORT-06 | Ground starts | Cold/running parking/runway/approach starts avoid collisions and align gear with actual surface | M2 |
| AIRPORT-07 | Ground operations | Parking brake, chocks, pushback/tow/service/refuel where supported; service state feeds aircraft state | M2 |
| AIRPORT-08 | Airport acceptance | Day/night approach/taxi/takeoff/landing for each airport class and detailed hubs with ground contact logs | M2 |

## WEATHER

| ID | Requirement | Observable acceptance | Milestone |
|---|---|---|---|
| WEATHER-01 | Offline atmosphere editor | Editable pressure/temperature/visibility/cloud/wind layers with deterministic saved presets | M5 |
| WEATHER-02 | Wind and shear | Layered wind, gusts, turbulence and crosswind affect the same solver atmosphere used by visuals | M5 |
| WEATHER-03 | Cloud and fog rendering | Consistent altitude bases/tops/visibility and no lighting discontinuity when entering cloud | M5 |
| WEATHER-04 | Rain and snow | Exterior particles, canopy droplets, audio and accumulation respond to intensity and relative motion | M5 |
| WEATHER-05 | Surface conditions | Wet/icy runway braking and rolling resistance modeled separately from visual wetness | M5 |
| WEATHER-06 | Icing support | Aircraft-specific accumulation, performance loss and anti-ice systems; absent support explicitly labeled | M5 |
| WEATHER-07 | Time and celestial state | Date/location/timezone/UTC map sun/moon/stars and day-night transitions reproducibly | M5 |
| WEATHER-08 | Season and visibility | Seasonal ground/foliage and fog/haze preserve contrast and georeferenced lighting | M5 |
| WEATHER-09 | Optional live weather | Explicit user-enabled fetch/cache/source age; offline fallback never blocks flight or silently changes scenario | M5 |
| WEATHER-10 | Weather tests | Calm/windy/storm/snow/low-visibility cross-state fixtures include measured FDM and rendered evidence | M5 |

## TRAFFIC

| ID | Requirement | Observable acceptance | Milestone |
|---|---|---|---|
| TRAFFIC-01 | Air traffic schedules | Airport-dependent departures/arrivals and enroute traffic with reproducible schedule seeds | M5 |
| TRAFFIC-02 | AI flight behavior | Performance-bounded climb/cruise/approach and coherent gear/lights; no teleport at tiles | M5 |
| TRAFFIC-03 | Traffic separation | Conflict/yield and runway occupancy prevent simultaneous takeoff/landing collisions in acceptance cases | M5 |
| TRAFFIC-04 | Road traffic | Moving cars follow eligible roads and preserve bridges/tunnels/direction; source gaps disclosed | M5 |
| TRAFFIC-05 | Ground agents | Airport vehicles respect taxi/runway boundaries and flight pause | M5 |
| TRAFFIC-06 | ATC interaction | Clearance/taxi/takeoff/approach/landing messages respond to actual flight/airport state | M5 |
| TRAFFIC-07 | Radio and ATC audio | Text/voice and frequency selection, subtitle/repeat and volume controls; no live network required for offline ATC | M5 |
| TRAFFIC-08 | Density and continuity | Adjustable density, offscreen streaming and despawn avoid performance spikes and ghost traffic | M5 |

## MARINE

User-requested18December2026 extension. All rows are OPEN; no ships have been added to the executable by this specification update. Detailed contracts: [Marine traffic](Specifications/MARINE-TRAFFIC.md). MARINE-12 is optional and separate from current sky/sun reflections.

| ID | Requirement | Observable acceptance | Milestone |
|---|---|---|---|
| MARINE-01 | Docked Boston cruise ship | At least one recognizable modern cruise ship is moored at a verified Flynn Cruiseport berth in the default Boston scene, visible during a normal Logan departure without searching far offshore. | M5 |
| MARINE-02 | Berth geography and scale | Use source-recorded WGS84 berth endpoints, orientation and vessel dimensions; the hull stays afloat beside the quay without intersecting land, piers, buildings or another ship. | M5 |
| MARINE-03 | Cruise and vessel visual models | Render curved hulls/bows/sterns, coherent decks/bridge/funnels, lifeboats, windows, surface materials and night appearance from credited references and compatible assets; inspect close and aerial LODs. | M5 |
| MARINE-04 | Visible harbor traffic mix | Default Boston harbor includes at least eight additional civilian vessels with at least four moving at startup; include ferry, tug, cargo and recreational archetypes in plausible water locations. | M5 |
| MARINE-05 | Water-valid marine routes | Moving vessels follow versioned offline water routes with verified channel/bridge/shore clearance and source-backed operating areas; no routes cross islands, quays, runways or nonnavigable polygons. | M5 |
| MARINE-06 | Continuous vessel motion and separation | Vessels follow arc-length routes with bounded speed, acceleration and turn rate; yield/hold maintains hull clearance; offscreen streaming and route cycling never visibly teleport or reset heading. | M5 |
| MARINE-07 | Wakes and water contact | Moving vessels generate coherent speed-dependent stern/bow wakes that follow recent paths, fade smoothly and remain above the correct local water surface; docked/stopped craft have no persistent propulsion wake. | M5 |
| MARINE-08 | Vessel and port night lighting | Vessel-type reference-backed port/starboard/stern/mast/deck lighting and terminal illumination remain legible at night with bounded emissive intensity and distance LOD. | M5 |
| MARINE-09 | Offline lifecycle and reproducibility | Ships/routes/assets run entirely offline with seeded traffic state, independent entity IDs and versioned data; flight pause freezes ships/wakes and streaming preserves state without changing aircraft, combat or joystick authority. | M5 |
| MARINE-10 | Marine rendering and frame budgets | Use bounded active sets, shared materials/instancing and screen-size LOD; retain current desktop/VR pacing and scenery, measuring real moving flight through Boston harbor with marine traffic. | M5 |
| MARINE-11 | Marine acceptance evidence | Tie native logic, route/asset audits, actual rendered dock/traffic/wake/day/night/low/high-angle captures, moving-flight timing and USB ownership checks to the exact package and data identities before claiming implementation complete. | M5 |
| MARINE-12 | Stable vessel water reflections | Optional later enhancement: render spatially registered vessel reflections on water with documented coverage/fallback and independent desktop/Quest performance and shimmer validation; do not label environment-only reflections as vessel reflections. | M5 |

## COMBAT

| ID | Requirement | Observable acceptance | Milestone |
|---|---|---|---|
| COMBAT-01 | Guns-only baseline | Player and opponent clean F-16 with no missiles/stores; easy nearby start and free-flight exit preserved | M5 |
| COMBAT-02 | Radar and visual acquisition | Detected contact, unlocked/locked world-view diamond and auto range scale tested across head angles | M5 |
| COMBAT-03 | Projectile physics | Inherit shooter velocity, gravity/drag/wind integration, swept collision and depth-tested tracers | M5 |
| COMBAT-04 | Opponent response | Visible bank/turn/pursuit/break and return fire; physical bounds documented separately from player FDM | M5 |
| COMBAT-05 | Encounter lifecycle | Ammo/health/victory/defeat/restart and paused/focus/menu invariants never leak stale shots or targets | M5 |
| COMBAT-06 | Test pilot | Acquire, lock, maneuver and fire via normal action mapping to win through genuine hits; fail if HUD/tracer/target absent | M5 |

## AUDIO

| ID | Requirement | Observable acceptance | Milestone |
|---|---|---|---|
| AUDIO-01 | Engine and airflow | Power/spool/airspeed/environment drives layered audio without sample discontinuities | M5 |
| AUDIO-02 | Spatial audio | Exterior/inside attenuation, Doppler and occlusion consistent with vehicle and camera motion | M5 |
| AUDIO-03 | Systems and alerts | Gear/actuator/impact/warning/radio sounds correspond to actual events and priorities | M5 |
| AUDIO-04 | Mix controls | Separate engine/weather/radio/UI volume, mute, pause fade and device-loss recovery | M5 |
| AUDIO-05 | Audio acceptance | Finite unclipped output, quiet cold shutdown, no callback allocations/stalls and original/licensed sample provenance | M5 |

## TOOLS

| ID | Requirement | Observable acceptance | Milestone |
|---|---|---|---|
| TOOLS-01 | Property inspection | Typed unit-tagged state tree and safe command API with subscriptions and finite-data validation | M6 |
| TOOLS-02 | Replay and recording | Timestamped aircraft/controls/weather/AI state plus seeded events; pause/scrub/replay doesn't command live world | M6 |
| TOOLS-03 | Save and restore | Versioned scenario includes aircraft configuration, route, systems, weather and state; incompatible save explains failure | M6 |
| TOOLS-04 | Tutorials and checkrides | Scripted prompts tied to real actions; taxi/takeoff/navigation/approach/fault scenarios and scored outcomes | M6 |
| TOOLS-05 | Aircraft packages | Version/capability/dependency/asset manifests and import validation; no untrusted script autoexecution | M6 |
| TOOLS-06 | Scenery authoring | Documented geodata conversion/airport editing with unit/datum checks and reproducible asset build | M6 |
| TOOLS-07 | Diagnostics and captures | Built-in screenshots, telemetry, input monitor, solver health and support bundle omit credentials/private data | M6 |
| TOOLS-08 | Accessibility/localization | Scalable UI, color-independent alerts, remapping and text externalization; test one alternate locale | M6 |

## NETWORK

| ID | Requirement | Observable acceptance | Milestone |
|---|---|---|---|
| NETWORK-01 | Opt-in multiplayer | Disconnected local play remains complete; joining uses explicit connection configuration | M6 |
| NETWORK-02 | Replication | Timestamp interpolation, stale entity cleanup, aircraft identity and consistent pose conventions | M6 |
| NETWORK-03 | External flight services | VATSIM or equivalent compatibility is researched/tested separately; unavailable integration shown honestly | M6 |
| NETWORK-04 | External hardware and displays | Versioned telemetry/input protocol, multi-monitor frusta and synchronized views | M6 |
| NETWORK-05 | Security and lifecycle | Validate message sizes/types/senders, no implicit LAN listeners, timeout/reconnect without freeze | M6 |
| NETWORK-06 | Server compatibility | Document reference server/client versions and run actual two-client session before claiming support | M6 |

## PARITY

| ID | Requirement | Observable acceptance | Milestone |
|---|---|---|---|
| PARITY-01 | Aircraft class inventory | List fixed wing, rotorcraft, glider, lighter-than-air and spacecraft capabilities as separate open rows until supported | M7 |
| PARITY-02 | Carrier and refueling | Deck motion/catapult/arrest/refuel behavior where supported with explicit benchmark aircraft and scenario | M7 |
| PARITY-03 | Global versus regional scope | Six-state release distinguished from global scenery; worldwide equivalence remains unfulfilled unless demonstrated | M7 |
| PARITY-04 | Cross-platform inventory | Windows current; macOS/Linux builds stay open until packaged and tested rather than inferred from engine portability | M7 |
| PARITY-05 | Rendering architecture | Compare effective scene/lighting features without requiring FlightGear implementation or renderer internals | M7 |
| PARITY-06 | Extension compatibility | FlightGear aircraft/Nasal/property APIs are not silently claimed compatible; enumerate actual supported formats | M7 |
| PARITY-07 | Reference differential suite | Pin aircraft/data/version and run matched state/input/environment cases in both simulators | M7 |
| PARITY-08 | Parity closure | Every target ID has fresh build-specific evidence; unimplemented or blocked requirements prevent complete equivalence claim | M7 |

## QUALITY

| ID | Requirement | Observable acceptance | Milestone |
|---|---|---|---|
| QUALITY-01 | Representative hardware | RTX5060 Laptop/8GB and32GB RAM measured at actual adapter1920x1080 settings; no software adapter acceptance | M7 |
| QUALITY-02 | Frame pacing | Proposed warmed median below16.7ms p95 below22ms p99 below33ms; no recurring250ms streaming stalls on60min route | M7 |
| QUALITY-03 | Memory and cache | Proposed steady VRAM below7GB RAM below24GB with bounded caches; compare60min trend not startup snapshot | M7 |
| QUALITY-04 | Thread ownership | Background workers only immutable data; game-thread scene/UObject commits budgeted and measured | M7 |
| QUALITY-05 | Graphics regression | No fallback shaders, invalid UV metadata, wrong winding, z-fighting or scene effects painting over cockpit in inspected fixtures | M7 |
| QUALITY-06 | Long-route reliability | Cross all six state boundaries and dense/sparse/coastal/mountain tiles without solver loss, empty terrain or orphan AI | M7 |
| QUALITY-07 | Freshness and reproducibility | Artifacts include source/binary/data hashes, timestamps, seeds, route and exact required-test identities | M7 |
| QUALITY-08 | User workflow acceptance | Start, joystick detection, calibrate, Fly, pause, focus loss, menu, reset/retry, exit tested on packaged executable | M7 |
| QUALITY-09 | Failure accounting | Keep failed reports and reproduction steps; synthetic inputs never claimed physical movement; missing evidence remains open | M7 |
| QUALITY-10 | Release handoff | Concise current status, remaining IDs, next milestone, controls/source ledger and runnable package delivered together | M7 |

## VR

| ID | Requirement | Observable acceptance | Milestone |
|---|---|---|---|
| VR-01 | Wired Quest 3S PC-VR | Packaged Windows app renders immersive stereo on physical Quest 3S through USB Meta Link and Meta OpenXR; no standalone APK, wireless path or floating desktop screen substitutes. | MVR |
| VR-02 | Runtime and plugin compatibility | Record and validate Unreal/OpenXR/plugin/Meta runtime/headset/driver versions; detect incompatible runtime without automatically changing global vendor settings. | MVR |
| VR-03 | USB connection qualification | Document data-capable cable/port/hub and record Meta USB test; qualify USB 3.x wired target and report lower-rate/charge-only/disconnected cases. | MVR |
| VR-04 | Explicit desktop and VR launch | Offer explicit mode/profile choice; packaged headset absence or Link failure yields paused desktop recovery or clear restart instructions without crashing or silently resuming. | MVR |
| VR-05 | Independent six-DOF head pose | Tracked head/eye pose uses predicted runtime presentation transforms independently of solver/control state; physical head movement cannot steer or add flight forces. | MVR |
| VR-06 | Physical cockpit scale and stereo eyes | Use runtime eye projections/offsets and calibrated metre scale; one-metre world-transform fixture within 1%, with actual-headset cockpit proportions and binocular depth reviewed. | MVR |
| VR-07 | Seated origin and recenter | Seated height/forward calibration and recenter work via menu/key/joystick without moving aircraft or changing dynamics; handle runtime reference-space changes. | MVR |
| VR-08 | Tracked-view comfort and desktop bindings | Do not clamp or smooth physical tracked pose with desktop limits; avoid artificial head bob; Q/A/M and desktop look cannot distort VR optical FOV, world scale or steering. | MVR |
| VR-09 | Binocular cockpit and effects | Both eyes render cabin, glass, shadows, weather, terrain, traffic, enemy and depth-tested tracers correctly at legal poses without one-eye artifacts, holes or cockpit overlays. | MVR |
| VR-10 | In-headset instrument legibility | Review gauges, radar, labels and warnings in physical Quest 3S at normal seated distance; record render/encode resolutions and provide seat adjustment or labeled magnifier. | MVR |
| VR-11 | Stereo HUD and target registration | Per-eye HUD/diamond/lead cue remains registered to enemy under head translation and bank; collimation implemented or disclosed; no mono overlay or tracers over cockpit. | MVR |
| VR-12 | Headset-visible menus and actions | Mission/weather/pause/health/recenter/Exit work in headset through joystick navigation/select/back; optional Touch ray uses same actions; normal play does not require headset removal. | MVR |
| VR-13 | Joystick-first flight controls | Retain calibrated joystick axis signs, throttle pickup, trigger and keyboard fallback; tracked head or Touch controller motion does not steer by default. | MVR |
| VR-14 | XR pause and trigger safety | Headset removal, lost tracking/focus/visibility, menus or Link loss pause simulation, clear controls and require readiness plus explicit Fly and trigger release before firing. | MVR |
| VR-15 | Link and XR session recovery | Handle USB unplug/replug, sleep, runtime restart and stale pose/session handles without teleport/crash/orphans; restore paused valid session or offer safe restart; never auto-switch wireless. | MVR |
| VR-16 | Headset audio routing | Route flight/radio/UI audio to selected headset with mute/levels and explicit desktop fallback; endpoint loss/recovery never resumes flight; no microphone permission required. | MVR |
| VR-17 | Dedicated VR graphics profile | Maintain separate desktop/VR quality and validate D3D12/stereo/AA/Lumen/Nanite/glass compatibility; negotiate supported optimizations without requiring eye tracking. | MVR |
| VR-18 | Native headset frame pacing | Qualify runtime-supported 72 Hz baseline or approved replacement; proposed CPU/GPU p95 <=12.5 ms each and p99 <=13.89 ms at 72 Hz; optional 90 Hz uses 10.0/11.11 ms; distinguish ASW half-rate. | MVR |
| VR-19 | Link transport and VR endurance | Run 60-minute wired physical-headset route with weather/combat/head motion; record cable/encode/compression/memory, <1% warmed missed app frames and at most two consecutive misses; latency calibration remains D-010. | MVR |
| VR-20 | Physical-headset release gate | Quest 3S USB packaged evidence, per-eye captures, actual joystick/head movement, human comfort/legibility review and versioned performance logs required; desktop/editor/mocks never close VR alone. | MVR |

