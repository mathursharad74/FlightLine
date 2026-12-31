# Flightline requirements and acceptance criteria

## Status vocabulary

**Implemented** means present in current source/package; **verified** names supporting evidence; **partial** means an aspiration is only partly delivered; **open** means it still requires implementation or evidence. A saved test proves its stated scope only. Proposed thresholds are marked explicitly and are not retroactively asserted to have passed.

## Product and user experience

The user began with a simple FlightGear-inspired simulator, then requested a Windows executable, realistic Boston/Logan scenery, RTX acceleration, stock C170B handling, free-look cockpit, migration to Unreal, and a substantially more realistic classic C172-looking cockpit. The current platform and aircraft selections supersede the original simple-graphics prototype. The user prefers autonomous completion, meaningful validation and concrete results; provide a plan when requested, then execute the approved scope.

| ID | Requirement | Priority | Current status / acceptance |
| --- | --- | --- | --- |
| PROD-01 | Deliver a runnable Windows desktop application on this PC. | Required | Implemented and packaged. Launch complete package from an unrelated working directory; no editor or system Python needed. |
| PROD-02 | Use Unreal Engine with native C++ gameplay and hardware acceleration. | Required | Implemented UE 5.8.3/D3D12/SM6. Verify actual runtime adapter is NVIDIA, not merely installed hardware. |
| PROD-03 | Run locally without internet, LAN clients or inbound network service. | Required | Local assets and loopback-only solver. No gameplay service credentials or firewall rule required. Verify all socket binds and runtime dependencies. |
| PROD-04 | Approach MSFS 2024 visual quality. | Aspirational | Partial. Treat as visual direction, not achieved equivalence. Prioritize correct forms, geography, PBR response and temporal stability. |
| PROD-05 | Keep rebuildable source, aircraft XML, asset provenance and licenses. | Required | Implemented source pipeline; preserve upstream notices. Every acquired asset needs source, rights, scale and import settings. |
| UX-01 | Starts paused; P resumes/pauses; focus loss pauses. | Required | Implemented; state logic tested. Never advance flight unexpectedly while the user works elsewhere. |
| UX-02 | Mouse is free by default; RMB captures only while held. | Required | Implemented/state-tested. Release RMB and Esc must return the cursor; focus loss must cancel look/control input. Native input checks remain distinct from unit evidence. |
| UX-03 | Visible Exit button closes game and cleans up backend. | Required | Implemented; shutdown protocol tested. A prior desktop click check was interrupted, so native Exit clicking is not marked verified. |
| UX-04 | Q zooms in and A zooms out, with on-screen buttons. | Required | Implemented/tested bounds. FOV 40–105 degrees; initial/recenter 85 degrees; buttons step 5 degrees. |
| UX-05 | Correct left/right/pitch signs on keyboard. | Required | Implemented and sign-tested. Left banks left; Right banks right; Down pulls up; Up pushes down. |
| UX-06 | Head movement cannot affect aircraft attitude or trajectory. | Required | Independent child camera; automation exercises this contract. |
| UX-07 | Recenter restores a predictable pilot eye. | Required | C/Home: yaw 0 degrees, pitch -10 degrees, lean 0, FOV 85. Test after look/lean/zoom and reset. |
| UX-08 | Preserve reset modes and flap notches. | Required | R airborne trimmed start, T runway start; F/Shift+F 0/10/20/30/40 degrees. Reset must adopt solver trim/throttle. |

### Current control contract

| Input | Action |
| --- | --- |
| Arrow keys | Elevator/ailerons; Down pulls up |
| W / S | Increase/decrease throttle |
| Z / X | Left/right rudder; A is reserved for zoom |
| Space | Brakes |
| F / Shift+F | Extend/retract one flap notch |
| [ / ] | Nose-up/nose-down trim through solver convention |
| P | Pause/resume |
| R / T | Airborne/runway reset |
| Q / A; wheel | Zoom in/out |
| M | Toggle mouse/touchpad look without a held button; press again to release cursor |
| I / J / K / L | Look up / left / down / right while held |
| RMB held | Mouse free look; release restores cursor |
| Esc | Free cursor and pause |
| C / Home | Recenter |
| Numpad4/6/8/2 | Look left/right/up/down |
| Shift+wheel; PgUp/PgDown | Lean and eye-height adjustment |
| On-screen Zoom/Exit | Mouse-accessible actions, non-focus-stealing buttons |

Current head limits: yaw ±165 degrees, pitch -75..85 degrees, lean X ±18/Y ±22/Z ±12 cm. The near clip plane is 1 cm. These are implemented limits, not aircraft ergonomic measurements.

## Flight dynamics and systems

| ID | Requirement | Current status / acceptance |
| --- | --- | --- |
| FDM-01 | Stock C170B 145 hp, O-300-A, fixed-pitch McCauley landplane. | Selected configuration. Do not silently substitute 170/170A, 180 hp conversion, 172 or 172RG. |
| FDM-02 | Use a six-degree-of-freedom force/moment solver. | JSBSim compiled C++ at 120 Hz. Python hosts transport/scheduling. No camera-based kinematics. |
| FDM-03 | Match C170B published mass, flap, fuel and speed limits. | Partial calibration. Source-of-truth table below and C170-SOURCES.md; distinguish IAS/TIAS/TAS and conditions. |
| FDM-04 | Handle exactly like a real C170B. | Open aspiration. Needs airframe-specific inertias, derivatives, propeller/engine data, measured responses and pilot evaluation. Proxy coefficients cannot establish this. |
| FDM-05 | Preserve correct control signs and frame conversions. | Automated signs and camera independence passed. Unit/schema changes require corresponding tests. |
| FDM-06 | Finite, stable integration across normal use, stall, ground reset and pause. | Selected solver tests pass. Expand envelope and step-size convergence; do not equate finite numerics with physical accuracy. |
| FDM-07 | Idempotent reset with explicit acknowledgement and state adoption. | Implemented reset IDs, retry and last_reset_id; transport/Unreal tests. Duplicate reset must not restart the aircraft. |
| FDM-08 | Pause maintains heartbeat/telemetry while stopping physics. | Implemented/tested. Orphan backend exits after 20 seconds without traffic; graceful shutdown immediate. |
| FDM-09 | Validate incoming telemetry sender, required fields, finiteness, reset identity and backend errors. | Implemented in the Pawn. Missing/stale/error telemetry freezes flight and reports status. |
| FDM-10 | Engine/fuel/propeller reflect actual aircraft behavior. | Partial. At about 121 MPH TAS near sea level model needs ~95 hp vs manual 100; proxy prop ~2245 RPM vs manual 2400. Fuel reserve not separately enforced. |
| FDM-11 | Tailwheel taxi/takeoff/landing faithfully modeled. | Partial dimensional contacts/resting attitude; ground loops, directional stability, landing distances and slip/spin behavior not comprehensively validated. |
| SYS-01 | Instruments reflect actual solver telemetry. | Main live gauges implemented; no invented engine sensor readings. Fuel is total gallons; heading is true. |
| SYS-02 | Functional electrical, pitot/static, navigation and radio systems. | Open; displays/controls mostly decorative. NAV OFF and bus OFF indicate missing systems; do not present fake moving-map or nav solution. |

### Established reference targets

These are source facts recorded during prior research, not new measurement results. Re-read the cited pages before recalibration.

| Quantity / conditions | Target |
| --- | --- |
| Normal gross / utility limit | 2200 lb / 1900 lb |
| Engine rated power | 145 hp at 2700 RPM |
| Wing area / span | Selected 175 sqft / rounded 36 ft |
| Fuel | 42 US gal total / 37 US gal usable; fuel station +48 in |
| CG at 2200 lb | +40.8..+46.4 in from firewall datum |
| Forward CG at ≤1733 lb | +36.4 in; interpolate forward boundary |
| Flap detents | 0/10/20/30/40 degrees; selected 1955 configuration includes 10 |
| Limits (true indicated MPH) | Va 115, structural cruise 140, VNE 160, flaps 100 |
| Power-off stalls, full gross/forward CG, zero bank | 58/56/54/52 MPH IAS at flaps 0/10/20/40 degrees |
| Stall warning | 3–5 MPH before stall |
| Climb, sea level 60°F, 2200 lb, full throttle | 690 ft/min at 89 MPH TIAS |
| Sea-level lean cruise, McCauley 7653, 2200 lb | 2300/2400/2500 RPM → 115/121/126 MPH TAS; 7.7/8.8/9.8 gal/hr |
| 5000 ft, 2500 RPM | 121 MPH TAS; 91 bhp; 7.9 gal/hr |
| Takeoff over 50 ft, hard level runway, zero wind, sea level 60°F | 1820 ft flap-up / 1625 ft flap 20 degrees |
| Landing over 50 ft, same published conditions | 1145 ft flap 40 degrees; approach 67 MPH TIAS |

Published ground rolls are approximate proportions, not independent precision targets. Current 30-degree stall behavior is interpolated. Keyboard rate commands are not measured yoke forces.

## Cockpit and visual quality

| ID | Requirement | Current status / acceptance |
| --- | --- | --- |
| CKP-01 | Classic analog C172 appearance guided by user images. | Partial original procedural reconstruction; user supplied full-panel layout is primary. Exact aircraft variant/dimensions remain unresolved. |
| CKP-02 | Rounded molded surfaces rather than angular boxes. | Arched panel, swept lip, smooth roof, fuller yokes and vents implemented. Still needs measured/art-directed mesh refinement. Inspect silhouettes at default/wide/oblique views. |
| CKP-03 | No unintended see-through cabin gaps. | Closed shell plus 63 opaque rays at nine eye positions. Intentional windows excluded. Inspect roof/floor/firewall, seams and every legal camera extreme in packaged rendering. |
| CKP-04 | PBR textures, shadows and natural lighting. | 2K CC0 leather/carpet and fine grain panel/headliner; direct and approximate bounce lighting. Needs aircraft-specific UVs/texture scale and varied lighting validation. |
| CKP-05 | Dense plausible instrument/radio/control layout. | Implemented main/nav/engine clusters, physical bezels/knobs, breaker strip, control placards and elapsed timer. Decorative systems must remain identified. |
| CKP-06 | Gauges are readable, aligned and correctly calibrated. | 4K atlas shared coordinates, gauge calibration automation, 40-degree close/60-degree oblique captures. Pressure-setting functionality and complete sensor simulation remain open. |
| CKP-07 | No depth fighting, reversed normals, stretched UVs or fallback materials. | Mesh checks plus render review; prior lip overlap, winding/tangent and missing-material faults corrected. Regression requires all visible sections use cockpit materials. |
| CKP-08 | Stable motion/zoom/head lean without flashing or clipping. | 30-second scripted sweep/six samples passed execution; visual samples reviewed. Not every-frame/all-lighting proof. |
| CKP-09 | Keep fixed-pitch 170B systems distinct from 172RG references. | No blue propeller-pitch or retractable-gear controls added. Use RG images for forms/lighting only. |
| CKP-10 | Do not use screenshots as baked cockpit textures. | Original geometry/gauge artwork. Reference UI, people, checklist text, scenery and tooltips are not assets or instructions. |

## Boston, Logan and performance

| ID | Requirement | Current status / acceptance |
| --- | --- | --- |
| GEO-01 | Real Boston geography and recognizable Logan airport. | Partial local 2023 MassGIS aerial layer, municipal outlines/heights and runway data. Elevation, airport-specific models and date reconciliation remain open. |
| GEO-02 | Correct excessive apparent downtown/airport building density. | Source correction produced 15,832 polygons / 333 holes from 16,098 features; excluded mobile/foundation/ruin/overhead-walkway/construction categories. No airport-boundary audit yet. Do not randomly delete genuine downtown buildings. |
| GEO-03 | Courtyards remain voids; heights use correct units. | Hole-aware triangulation and US-survey-feet→metres conversion; geometry tests available. Validate against aerial overlays. |
| GEO-04 | Photorealistic surfaces and appropriate building/airport forms. | Partial repeated facades; proper terminals/garages/jet bridges/tower, terrain, roads, trees and water need work. |
| GEO-05 | Remain offline by default. | Local package. Online Cesium/Google tiles are an optional future alternative requiring a separate user decision, rights and service setup. |
| PERF-01 | Use the RTX 5060 effectively within 8 GB VRAM. | Actual adapter/timings recorded. Optimize frame time/quality and memory, not utilization percentage. |
| PERF-02 | Maintain responsive 1080p gameplay as detail increases. | Current short route medians 61–71 FPS. Proposed future target: sustained ≥60 FPS where feasible, p95 ≤20 ms, measured after warmup with agreed workload; not a current full-flight guarantee. |
| PERF-03 | Manage texture streaming, mipmaps, LOD and draw calls. | Partial asset/chunk approach. Reserve 4K for visible close detail; benchmark after geometry/material changes. Record VRAM/CPU/GPU pressure before further expansion. |
| PERF-04 | Visual stability is part of graphics performance. | Paused frame deltas reported separately from FPS; inspect shimmer/ghosting/exposure, do not demand byte-identical TSR/Lumen output. |

## Release and evidence

| ID | Requirement | Current status / acceptance |
| --- | --- | --- |
| QA-01 | Test actual C++ solver, transport, engine logic and packaged renderer separately. | Distinct tests/reports exist. No syntax-only or NullRHI result substitutes for image review. |
| QA-02 | Fresh reports tied to exact source/package. | Latest named build/test logs and JSON snapshots supplied. Compare timestamps and required test names; do not accept stale snapshots. |
| QA-03 | Verify mouse/exit, reset and focus behavior on Windows. | Logic/transport verified; native Exit click remains open. Record actual UI observations separately. |
| QA-04 | Retain source rights and avoid unlicensed redistribution. | CC0/GIS/solver notices and reference policy documented. Publicly viewable does not mean redistributable. |
| QA-05 | Preserve reviewable progress and accurate handoff docs. | This handoff, existing source guides and evidence; reconcile stale guides when updating behavior. |

Unresolved product choices: retain intentional 170B physics / 172 appearance hybrid or implement a single coherent aircraft; exact 172 cockpit year/avionics; quantitative definition of photorealistic completion; depth of interactive avionics; future controller/head-tracker support; offline geographic extent. None blocks routine improvements to the current approved configuration, but dependent changes should not silently decide them.




## Massachusetts environment and offline weather expansion (25 October 2026)

| ID | Requirement | Current acceptance |
| --- | --- | --- |
| ENV-01 | Offline statewide Massachusetts measured terrain and source imagery | 300 tiles staged with coverage masks; 39.0625 m terrain sampling, integer-metre source precision. Independent holdouts/seams checked; statewide rendered route QA open. |
| ENV-02 | Natural source-masked trees, shrubs and grass | Runtime instancing, categorical masks and geometric/streaming regression checks implemented. Forest visual inspection pending. |
| ENV-03 | Moving road traffic | Real mapped surface polylines, finite measured ground and pause behavior; packaged 150 simulated/148 visible with actual motion. Junction/bridge/one-way simulation incomplete; road presentation refinement in progress. |
| ENV-04 | Source-backed runway lighting | FAA color transitions implemented and packaged night patterns inspected. Existing approximate Logan endpoints; current surveyed features and approach systems incomplete. |
| ENV-05 | Realistic aircraft/airflow/weather sound | Original procedural telemetry-driven synthesis implemented. Real O-300 sample recordings and subjective acoustic validation incomplete. |
| WX-01 | Adjustable offline weather menu | V menu, presets plus wind FROM/speed, extra gust, turbulence, rain/snow, cloud, visibility, temperature and QNH. Opening pauses/releases cursor. Packaged layout/interactive review pending. No live weather dependency. |
| WX-02 | Flaps and wind/weather affect flight dynamics | All five flap detents and actual JSBSim wind/gust/Dryden/density/QNH exercised by 48 weather/flap and 35 UDP integration checks. Exact transient/control-force validation unavailable. |
| WX-03 | Rain/snow, windshield water, wet surfaces and clouds | Windshield rain visually confirmed after shader repair. Exterior precipitation exposure/cloud visibility under repair. No icing, snow accumulation or wet-runway braking claims. |
| QA-ENV | Packaged graphics and GPU validation | 13 engine tests pass; packaged shader/UV failures fixed. Short weather frame p95 around20 ms at1920x1080, not a sustained-flight guarantee. Further source refinements require fresh build/captures. |
