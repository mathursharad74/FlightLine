# Interface control document

TARGET v2. Existing backend.py is an unversioned JSON/UDP v1 transport. This document does not claim wire compatibility or silently change its meaning. Introduce a v1 adapter and explicit v2 handshake before using these fields. SI measurements below are numeric, finite and double precision unless specified otherwise.

## ICD-01: frames and units

Global authority: WGS84 geodetic(latitude_deg,longitude_deg,ellipsoid_height_m), or ECEF position_m and quaternion. Latitude[-90,90], longitude normalized[-180,180), heading[0,360). Height must include vertical datum identifier. Orthometric height H = ellipsoid height h minus geoid separation N; never infer N from terrain.

Local physics/navigation uses NED: north,east,down metres. The aircraft body frame is forward,right,down. Quaternion `body_to_ned_wxyz` rotates a body vector into NED; its norm must be within1e-3 of1 before normalization. Angular velocity body_rad_s has roll/pitch/yaw components. Positive body roll is right wing down; positive pitch is nose up; yaw heading increases clockwise viewed from above. Verify these conventions with vector tests rather than Euler sign guesses.

Unreal local rendering uses X=north,Y=east,Z=up and centimetres: local NED(n,e,d) →100(n,e,-d). An origin record contains ECEF position, tangent rotation and monotonically increasing origin_generation. Origin shifts change rendering transforms only, never geodetic authority or physical velocity. Keep transformations composed explicitly; quaternion conversion is a basis transformation, not component renaming.

True wind-FROM degrees: v_n=-speed*cos(direction),v_e=-speed*sin(direction),v_d=0 before vertical flow. Air-relative velocity equals ground velocity minus wind. IAS/CAS/TAS/Mach are different named fields; pressure altitude, QNH indicated altitude, MSL orthometric altitude, ellipsoid height and AGL must not share a generic `altitude` property.

Presentation conversions: feet=metres/0.3048; knots=m/s×1.94384449244; fpm=m/s×196.8503937; pounds=kg×2.20462262185. Internal fuel is mass_kg. Every pressure field names Pa or hPa; temperature names K or C. Screen/UI strings are never machine telemetry.

## ICD-02: clocks and scheduling

- `sim_tick`: uint64, fixed step1/120s for current JSBSim configuration. `sim_time_s=sim_tick/120` within a generation; changed integration step requires scenario metadata.
- `wall_monotonic_s`: process-local health/input timing; not comparable between hosts until negotiated offset. UTC timestamps identify artifacts and scenarios, not simulation integration.
- `time_scale`: TARGET supported0(paused),1,2,4 initially; higher requested values are rejected or explicitly degraded. Time scale changes tick consumption, not per-step integration size.
- Pause freezes sim_tick and simulation-domain events while health/input/network heartbeats continue. Render interpolation may not extrapolate unbounded motion after stale telemetry.
- Commands sampled up to120Hz; state publication60Hz target. Renderer interpolates the two latest validated snapshots; maximum visual extrapolation100ms, then freeze and show stale. Health failure remains3s; extrapolation stop and failure declaration are distinct events.

## ICD-03: envelope and ordering

| Field | Type / rule |
|---|---|
| protocol | Literal `flightline/2` |
| kind | HELLO,READY,CONTROL,STATE,RESET,ACK,ERROR,SHUTDOWN |
| session_id | Opaque128-bit identifier; regenerated for new backend ownership |
| reset_id | uint64; increment per reset; only current acknowledged generation accepted |
| sequence | uint64 monotonic per sender/session; duplicate or older packets ignored |
| sim_tick | uint64 for state; expected generation tick for stateful commands |
| payload | Kind-specific object; unknown optional fields ignored, missing required fields rejected |

Datagrams UTF-8 JSON,≤16384bytes including envelope. Reject NaN/Infinity, invalid UTF-8, excessive nesting, wrong types, invalid enum/range, unexpected sender address/port, wrong session/reset, and impossible tick regression. Do not partially apply an invalid CONTROL/STATE. Log a bounded counter/reason, not unbounded payload text. Only loopback is bound by the local adapter. A remote protocol requires separate authentication/rate-limit/ownership design.

HELLO carries supported protocol versions, aircraft_id/configuration hash, integration step, scenario hash and capabilities. READY confirms selected version, source/model hashes and initial readiness. No intersection → explicit incompatible error, no RUNNING. CONTROL packets are full snapshots for analog actions plus sequence-tagged edge commands. Continuous trigger is a held boolean; one-shot reset, lock and gear-toggle use event IDs and acknowledgments so retries cannot toggle twice.

## ICD-04: command payload

| Field | Range | Interpretation / reject behavior |
|---|---|---|
| elevator,aileron,rudder | [-1,1] | Normalized pull-up/right-roll/right-yaw; adapter owns solver signs |
| throttle | [0,1] per engine | Aircraft profile maps idle/dry/augmentation detents; no universal gain implied |
| trim_pitch | [-1,1] | Aircraft-defined trim authority, separately from stick |
| brakes_left,right | [0,1] | Wheel brake demand; cannot become gun fire by transport reinterpretation |
| flap_target | enum/detent/profile scalar | Unsupported manual flap request returns capability error; automatic LEF not overwritten |
| gear_target | UP or DOWN | Desired stable state, not repeated toggle |
| speedbrake_target | [0,1] | Desired travel subject to aircraft constraints and actuator rate |
| trigger_held | bool | Combat action; suppressed outside RUNNING or when a blocking menu/focus/input fault exists |
| paused | bool | Heartbeat state; explicit lifecycle guards remain authoritative |
| weather_generation | uint64 | References atomic validated weather snapshot |

Nonfinite or out-of-range values reject the packet; normalization/clamping happens at input boundaries and is observable. Missing action is not assumed to mean release except after command-stale timeout. Command stale250ms sets neutral control demands, holds safe power according to aircraft profile, pauses lifecycle and requires explicit resume. Do not infer a safe throttle setting from jet/piston generic assumptions.

RESET includes desired scenario mode, geodetic start/datum, true heading, IAS or ground velocity (mutually exclusive), mass/fuel/system preset and deterministic seed. ACK echoes reset_id/event_id and resolved initial state. Retry pending RESET every200ms; after5s present reset timeout; manual retry creates a new generation. Old acknowledgments cannot release reset pending state. Adopt resolved trim and throttle only from the matching acknowledgment.

## ICD-05: state payload

Required: aircraft_id/configuration hash; geodetic/ECEF pose; body_to_ned quaternion; ground_velocity_ned_mps; angular_velocity_body_rad_s; IAS,TAS,Mach; alpha,beta radians; load factor; sim_tick; mass_kg; fuel_mass_kg by tank; engine state/N1/N2/thrust/temperature; actuator measured positions; ground contact flags; terrain authority/version; instrument power/validity/failure flags; weather_generation and origin_generation; last acknowledged event/reset; health/error codes. Optional families must be capability-tagged, not fake zero values for absent sensors.

Renderer receives a validated immutable snapshot. Property names include units/frame in registry metadata; every property has one owner, read/write policy and version. Instrument subsystem derives indications using sensor/power state; FDM true values are not automatically displayed as valid instruments after a sensor fault.

## ICD-06: configuration and persistence

Scenario: schema/version/id, vehicle configuration, geographic start and mode, environment fields/seed, route/nav-cycle, traffic/combat settings, faults, selected data-pack hashes and optional service flags. Save atomically via temporary file+replace; retain previous valid file. Reject unknown major version and missing required aircraft/pack before loading. Migrations are explicit and keep original data.

Device profile: stable hardware identity, axis/button map, calibration endpoints/center, curve, deadzone, inversion, assigned action and profile_version. Never use discovery index alone as persistent identity. Settings file contains no service secrets. Optional credentials use platform-owned storage outside scenario/diagnostic archives.

## ICD-07: terrain/airport and recording interfaces

Surface query input: ECEF/geodetic point, query purpose and data generation. Output: valid flag, surface kind, height in named datum, local normal, friction/condition profile, rendered triangle/tile ID, source uncertainty and pack generation. No-data returns invalid, never zero. Bridge/roof/terrain/runway queries select the relevant physical surface rather than the highest arbitrary raster value.

Recording header contains schema, scenario/model/data/nav hashes, build identity, clock step, seeds and frame conventions. Frames contain timestamped state and event deltas with periodic full snapshots; record dropped frames. Playback restore resolves all identifiers before presenting state. Live-control channels remain disconnected while playback state is selected.

## ICD-08: budget and error taxonomy

Owner domains: input worker, native/FDM simulation, main-thread scene/UI, asynchronous tile preparation, audio callback and optional network worker. Immutable snapshots cross domains; no UObject access on data workers. Game-thread handoff must compare generation/cancellation before commit. Audio callback uses bounded lock-free values and no disk/device discovery/heap-heavy work.

Error families: CONFIG_INVALID,MODEL_UNAVAILABLE,PROTOCOL_MISMATCH,RESET_TIMEOUT,SOLVER_STALE,STATE_INVALID,INPUT_STALE,PACK_MISSING,DATA_NODATA,SHADER_FALLBACK,SERVICE_UNAVAILABLE,REPLAY_INCOMPATIBLE. Include origin owner and action (retry/reconfigure/offline fallback), preserve last valid state, rate-limit repeated notifications. An ERROR never implicitly grants resume permission.

## ICD-09: OpenXR presentation and Link session

TARGET, local presentation boundary only; no new solver UDP fields or remote listener are required. The XR adapter shall publish immutable runtime/session identity, negotiated capabilities/refresh, reference-space type/generation, predicted display time in its declared XR clock, per-eye pose/projection, head pose, orientation/position validity and tracking/focus/visibility flags. Keep runtime clock conversion distinct from solver sim_tick and process monotonic health time. Never compare unrelated clock epochs directly.

Use the engine's supported OpenXR-to-Unreal basis conversion and a recorded world-to-metres scale; test handedness/axes instead of copying quaternion components. Own aircraft pose in the solver, seated origin in the view calibration service, tracked head/eyes in XR, and UI selection in the action layer. Compose these transforms in the order defined in VR-QUEST-LINK.md. Origin rebase/reference-space change shall update the presentation transform generation atomically without moving the physical aircraft. Do not serialize a live OpenXR handle into settings/replay.

XR state events shall be queued safely to the game lifecycle owner; never manipulate UObjects from an arbitrary runtime callback. Session not-visible/focused, pose invalidity, removal and Link loss latch separate reasons that suppress flight/trigger commands. A paused simulator continues XR frame delivery and valid head tracking. Re-entry requires a valid new session/reference space and explicit Fly; lost handles/swapchains/actions cannot be reused. XR_UNAVAILABLE, XR_TRACKING_LOST, XR_SESSION_LOST and LINK_UNAVAILABLE shall have actionable desktop and headset diagnostics where available.

Settings shall separately identify desktop/VR mode, seated calibration, VR quality profile, requested supported refresh, UI placement and audio endpoint preference. Validate schema/ranges and preserve desktop FOV/bindings. Vendor-global runtime/codec/bitrate settings are observed metadata or user instructions, not silently rewritten configuration. Do not add headset movement to normalized aircraft controls. See V-VRSETUP/V-VRPOSE/V-VRPLAY/V-VRPERF.

## ICD-10: Marine scenery and routes

Versioned local JSON manifest, schema1; no runtime service. Record dataset/model/source/license hashes, units and datum. Vessel: unique stable ID, archetype/model/material/LOD IDs, dimensions_m (length/beam/draft/waterline), moored or route-following state, berth_id/route_id, normalized route progress, speed_mps, target speed, simulation seed and spawn generation. Berth: WGS84 water-side endpoints/orientation, usable length/beam envelope, local water-height source/datum/uncertainty and clearance. Route: ID/revision, ordered WGS84 waypoints, source waterbody/channel IDs, speed/turn/clearance constraints, bridge clearance where applicable and end/loop behavior. Bounds:<=4096waypoints per route and<=32active background vessels by default high preset, plus the cruise landmark; invalid/duplicate IDs or nonfinite/out-of-region points reject that record. These are proposed implementation bounds.

Use the existing simulation clock and units/frame contracts. Render position/heading derives from route state; render LOD never changes authoritative route progress. Wake history contains timestamped past positions with bounded lifetime/count, not permanent actors. Freeze route/wake clocks on flight pause; restore by ID/revision/progress without backfilling unseen wakes. Missing/incompatible models/routes produce a bounded status and disable the affected entity. Credits and geographic provenance are required before publishing a pack. Expose debug snapshots of entity ID, route progress, waterline, speed, visibility/LOD and wake count for acceptance; no debug overlay is required in normal play.

### Manual trailing-edge command extension —18December2026

The existing flaps normalized0..1 CONTROL field gains an optional Boolean flaps_manual for the fighter bridge. Absent/false retains the original automatic trailing-edge schedule; true selects the rate-limited manual target, with extension inhibited at/above250KIAS and retraction allowed. Reset clears the override. STATE flap_degrees reports actual symmetric trailing-edge travel for the fighter; lef_degrees separately reports automatic leading-edge travel, and flaps_manual reports override mode. Speedbrake/gear remain separate properties. Version/package the executable, bridge and modified model together; an old bridge must not silently be described as supporting this extension.
