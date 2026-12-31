# Verification specification

These procedures are planned acceptance work, not results. A procedure covers a family of checks; execute the applicable parent criterion as well as these steps. Preconditions and unresolved calibration decisions must be recorded. An unavailable oracle, device, source dataset or reference build yields BLOCKED, never PASS.

## Common report contract

Each result shall identify procedure and parent IDs, source revision, executable/solver/model/data hashes, UTC time, hardware/driver/settings, fixture revision, seed, input method, steps, expected/actual measurements, raw logs/captures, limitations and reviewer. Preserve failures. Report each subcase separately: PASS, FAIL, BLOCKED or NOT_RUN. Synthetic input, physical device movement and human visual judgment shall be labeled independently. A documentary link check is not executable acceptance. Use the existing parent evidence schema when closing requirements; this specification does not bypass `Tools/audit_parity.py`.

Fixtures shall be versioned and immutable for a run. Use a fake clock only for deterministic component tests and real wall time for integration health checks. Any numerical comparison requires units, absolute/relative tolerance, sampling interval and reference identity. D-004/D-005/D-008 block final claims where those values remain TBR. Save actual values even when a threshold passes.

## V-LIFE

Setup: packaged app in a path containing spaces, launched from an unrelated directory without editor/system Python, installed aircraft and a known airport fixture. Steps: launch; wait through initialization; verify PAUSED_READY and free cursor; attempt resume with readiness false; explicitly Fly; pause; reset; retry; exit. Repeat launch/exit 20 times. Observe simulation ticks, child process IDs, ports, device handles and UI state transitions. Expected: startup resolves or explains failure within 15 s; invalid guards never run; valid reset returns paused; exit releases owned resources within 3 s; process/port counts return to baseline each cycle. Capture a failed dependency and failed reset case too.

## V-OFFLINE

Setup: all optional integrations disabled, cached local package only; record active adapters/listeners. Disable external network in the test environment and launch. Fly, change offline weather, reset, save/load and exit. Expected: no external DNS/download requirement, missing optional service cannot delay local readiness, loopback IPC remains local, all selected installed data works. Repeat with a deliberately unavailable optional endpoint and verify bounded timeout/fallback without changing offline weather silently. Record actual socket bind addresses rather than infer offline operation from a disconnected icon.

## V-STATE

Record authoritative simulation tick and pose together with render, UI, AI, weather, projectile and audio clocks. Run 10 s at 1x, pause 10 wall seconds, then 2x and 4x where supported. Expected: 120 Hz base stepping, no simulation-domain advancement in pause, correct declared scaled time, responsive menus/health polling, one pose owner. Pan/lean/zoom cameras while holding zero controls and verify no command/state perturbation beyond baseline deterministic tolerance. Force a frame delay above the 200 ms catch-up limit and verify documented pause/fault rather than unbounded catch-up.

## V-FAULT

In separate runs remove focus, disconnect the controlling device, stop the owned solver, delay state delivery, fail a scenery read and fail an audio device. Measure detection with real monotonic time. Expected: input stale at 250 ms and solver stale at 3 s trigger the specified pause/fault path within one additional health evaluation; blocking menus pause; a nonessential audio fault does not corrupt flight. Recover/reconnect without automatic resume; held fire remains suppressed until released. Two simultaneous pause reasons require both to clear. UI transitions shall be reflected within 100 ms of the state transition; record polling delay separately.

## V-INPUT

Component fixture: enumerate two stable device identities; sweep raw min/center/max, just inside/on/outside deadzone, inverted axes, asymmetric endpoints, malformed calibration and binding collisions. Check normalized signs and saturation against AIRCRAFT formulas. Integration: physically deflect attached joystick, test startup with displaced stick/lever, F9 released-stick calibration, throttle pickup, hotplug and focus; separately inject normal-action events for regression. Verify mouse look toggle and I/J/K/L/Q/A with touchpad, click Fly/Pause/Exit, and no unintended flight actions. Measure p95 sample-to-command latency below 30 ms warmed; report capture/display latency separately. Never label injected motion as physical joystick evidence.

## V-PROTOCOL

Use a controlled loopback peer implementing the negotiated interface. Send valid baseline, truncated/oversized JSON, missing keys, NaN/infinity, wrong types/ranges, wrong sender/session/reset, duplicate/reversed sequences, unknown version and old reset acknowledgment. Expected: atomic rejection with reason counter, last valid state retained, no partial instrument update. Delay matching reset acknowledgment; requests repeat every 200 ms and fail at 5 s without becoming RUNNING. Deliver a previous-generation frame after successful retry and verify rejection. Run both the existing adapter and v2 contract suites if both are supported; absence of v2 is a gap, not a v1 failure.

## V-GEODESY

Use independently computed WGS84/ECEF fixtures: Boston, western NY, northern NH, state corners, sea level and high altitude; include longitude wrap and near-pole tests for reusable transforms. Round-trip geodetic/ECEF/local coordinates with <=1 cm position error where double precision is specified. Verify north/east/up axes, body-forward/right/down signs, quaternion normalization, feet/metres, knots/m/s and wind-FROM cardinal directions. Rebase while flying across tile boundaries and compare global pose/velocity before/after. Test a known geoid separation with both ellipsoid and orthometric heights; omitting datum metadata must reject import rather than assume zero separation.

## V-COVERAGE

Clip pack validity footprints to fixed official MA/NY/VT/CT/RI/NH polygons. Compute covered/missing land area and list every uncovered polygon including islands; a bounding rectangle is not coverage. Verify checksum/source dates/native spacing/quality tier/nodata masks for every manifest entry. Sample each state boundary, coast, island and interior tier transition. Expected: full declared valid coverage or explicit unmet rows, no resampled source advertised as finer measured accuracy, no third-party imagery redistributed without rights. Compare Boston building footprints/heights and Logan terminal/hangar counts against dated independent references, retaining mismatch lists.

## V-SURFACE

Hold out independent elevation checkpoints from terrain generation. Record residuals, bias, RMSE, maximum, datum/measurement uncertainty and source quality by tier; D-005 supplies approved external accuracy thresholds. At tile/airport/bridge seams measure converted neighboring heights <=0.25 m apart and rendered-versus-collision surface <=0.1 m locally. Sweep wheel contact across runway slope, displaced threshold, terrain and water/bridge fixtures. Test nodata and conflicting sources. Expected: no artificial zero-height fill, no unreported flattening, no gear jump from an LOD/rebase; pipeline agreement alone must not be reported as real-world elevation accuracy.

## V-STREAM

Fly cold-cache and warm-cache routes through dense Boston, Logan, rural forest, mountains, coast/islands and all six state boundaries at the fastest supported speed. Inject slow reads, corrupt tile, canceled request and stale prepared generation. Record request/decode/prepare/commit timing, queue/cache sizes, fallback IDs and collision readiness. Expected: immutable worker results, game-thread commit target <=2 ms per frame, bounded queues, no stale generation commit, no missing collision in reachable area, visible diagnostic coarse fallback on failure. Repeat with origin rebases and rapid reversal; old tiles retire only after replacements are usable. Evaluate frame gates under V-PERF, not just average loader time.

## V-SYSTEMS

For every supported aircraft capability, build a cause/effect matrix with initial state, command, dependency, delay, consumer and recovery. Run cold start/shutdown, fuel selector/pump/starvation/imbalance, battery/generator/bus/breaker loss, hydraulic pressure/gear/brake and supported environmental/anti-ice faults. Expected: measured actuator/system state drives forces, instruments, sounds and warnings; unsupported controls are disclosed. Verify checklist success from actual state, not click count, and autostart logs every assist action. Invalid/contradictory commands must preserve a valid state. Test reset clears injected faults according to scenario policy.

## V-FDM

Use configuration-matched public reference tables/traces and identify which quantities are unsupported. Matrix: minimum/nominal/maximum approved mass and CG, low/mid/high altitude, approach/cruise/high-speed, calm/crosswind/turbulence. Record trim residual force/moment, control-pulse response, energy/thrust, stall/departure, flap/speedbrake actuator lag, taxi/brake/slope/gear transitions. Compare against approved D-004 tolerances; cannot substitute generic Cessna data for the F-16. Repeat fixed input/weather seed at 120 Hz for determinism; report max state deviation and integration sensitivity. Nonfinite or envelope failures must enter the documented fault state, never publish invalid pose.

## V-NAV

Use synthetic surveyed station/airport geometry plus a pinned real navigation cycle. Tune active/standby and swap; verify station identity, frequency stepping, VOR TO/FROM/CDI, DME slant distance (including directly overhead), ADF relative bearing and true/magnetic conversion. Fly both sides of LOC/GS and GPS cross-track; pass route leg/hold/discontinuity edits and invalid fix handling. Test heading wrap 359/0, AP armed/capture/reversion, manual override, saturated climb and sensor/power failure. No AP direct pose writes. Proposed settled heading/altitude targets are ±2 degrees/±100 ft under the specified fixture; record settling time and D-004 limitations. Verify transponder state and every claimed warning separately rather than assume a displayed code proves traffic alerting.

## V-WEATHER

Saved fixtures: calm, layered crosswind/shear, seeded gust/turbulence, rain, snow, low visibility and temperature/pressure extremes. Inspect fields at layers and transitions in solver and renderer; compare air-relative velocity with ground velocity minus wind. Apply editor changes atomically over the specified 5 s transition; pause must freeze simulation-domain evolution. Record precipitation direction, canopy occlusion, sound, fog/cloud entry, surface friction and supported icing separately. Compare sun direction to pinned independent ephemeris (proposed <=0.5 degrees, reference TBR). Invalid settings fail without partial update; optional live-weather failure retains disclosed offline preset. Visual rain alone cannot pass wet-braking or icing tests.

## V-TRAFFIC

Use seeded arrivals/departures, head-on/crossing runway reservations, road intersections, bridge/tunnel and airport service routes. Observe each entity ID through offscreen streaming and pause/reset. Expected: bounded performance, coherent lights/gear and routes, no teleport/duplicate, road direction/lane continuity, yield and runway occupancy exclusion. Verify traffic density zero/low/high and changes without a spawn spike. Exercise ATC request/readback/amend/cancel/completion with correct and wrong frequency, text/voice/repeat/subtitle controls offline. Assert messages reflect actual clearance/aircraft/airport state, not a prerecorded sequence independent of actions.

## V-COMBAT

Use the fixed one-enemy guns-only encounter and normal action driver. Radar boundary sweep: 0.8299/0.8300/0.8301, 0.9599/0.9600/0.9601, 1.6499/1.6500/1.6501 and 1.9499/1.9500/1.9501 km approached from both scales, plus no-contact/invalid/5 km cases. Assert exact ordered hysteresis in COMBAT.md. Sweep lock azimuth ±60 degrees, elevation ±35 degrees and forward-plane sign; independently pan/lean head and verify world diamond projection and color.

Fire stationary and maneuvering shots: check muzzle transform, inherited shooter velocity, gravity/drag/wind versus independent integration, swept crossing-target/obstacle collision and one damage event per projectile. Verify 12 Hz representative cadence, ammo 240, 26 damage/four-hit enemy defeat under the current profile. Capture depth-tested tracer clearance against cockpit in all allowed head extremes; fail on cockpit overlays. Exercise pause-held trigger, death, reset and stale frames. Preserve raw trajectories and screen captures; neither direct health injection nor absent rendered target can count as a successful test pilot.

## V-REPLAY

Record a seeded sortie containing weather edit, route edit, fault, combat, pause and origin shift. Replay at supported rates, pause/scrub and return to live mode. Compare state/events with the declared same-build tolerance and verify no live controls are issued in replay. Save/load mid-flight including system/solver state; compare continuity. Corrupt version/hash, remove a model/tile and load unsupported schema. Expected: explicit rejection or versioned migration before mutation, preserved current session on failure. Repeat on another build only as a compatibility test with declared limits, not assumed determinism.

## V-PERF

On recorded RTX5060 Laptop/8GB, 32GB RAM and actual 1920x1080 adapter/settings, log first-run and warmed routes separately. After documented warm-up fly 60 minutes across dense/sparse/coastal/mountain/airport scenes with combat, rain and head movement. Save every frame time and CPU/GPU/IO counters; calculate median/p95/p99 and count/location of >250 ms stalls. Target <16.7/22/33 ms and no recurring >250 ms streaming stalls; record VRAM <7 GB and process working set <24 GB as proposed budgets. Compare memory/queue/entity trends across repeated resets against D-008 steady-state bands. Disclose thermal throttling, capture overhead and missing counters; average FPS alone fails this procedure.

## V-PACKAGE

Rebuild using recorded dependencies and manifest, verify every shipped hash and required license/attribution, then run on a clean supported Windows environment outside the checkout. Delete/alter one dependency and data tile in copies; verify clear error/fallback and rollback to last accepted package. Exercise configuration precedence, invalid settings, interrupted atomic write, paths with spaces and read-only install directory. Inspect credits and source ledger against all shipped files. Package completeness, rights review and launch are separate subresults; one cannot stand in for the others.

## V-PLAYER

Drive the packaged user workflow: start, identify actual joystick, calibrate, Fly, look around with touchpad/mouse/keys, Q/A zoom, menus, pause/focus loss/reconnect/reset/retry, acquire nearby enemy and win by real gun hits, exit. Capture rendered state and normalized-action telemetry together. In a separate human visual pass inspect >=19 front/side/rear/roof/floor/lean poses and moving views under front/edge/back sun and night, rain/snow. Compare reference-matched proportions, rounded silhouettes, closed interior, glass/glare, gauges/HUD legibility and seams. Catalogue each artifact with reproducible pose and severity; any unexplained visible hole, tracer overlay or placeholder shader prevents visual closure. Audio review includes cold silence, engine transitions, wind/rain, alerts and unclipped mix. Human review must be identified as such.

## V-NETWORK

Start disconnected and verify offline functionality and bind addresses. Explicitly enable each supported integration and negotiate version; malformed/oversized/stale/duplicate peer messages must not mutate local authority. Run two real supported clients for replication/server claims, disconnect/rejoin and age out entities. Test remote display framing and synchronization separately from local mirrored screens. Optional live weather and external service adapters need actual compatible endpoint evidence; unsupported VATSIM-equivalent integration remains BLOCKED. Record ports/versions/trust settings and timeout/reconnect outcomes.

## V-TRACE

Validate each current parent ID appears exactly once in traceability.json, all system/procedure/decision references resolve, section anchors exist and parent status counts remain unchanged except explicitly added requirements. The December 13 baseline contains 163 parents including 20 VR extensions. Inspect every mapped criterion for a concrete behavioral contract; a generic domain link is insufficient if it omits the feature. Pin reference revisions and execute differential fixtures before claiming FlightGear equivalence. Run the parent evidence auditor: a CHECKED row without fresh matching executable/data/report artifacts shall fail release validation. Record documentary coverage separately from the number of implemented or verified parents.

## V-VRSETUP

Setup: physical Quest 3S, data-capable USB cable/port, installed Meta PC Link app/runtime and packaged Windows build. Record software/plugin/driver versions, cable/port/hub, headset identity, wired transport and USB connection-test result. Launch immersive VR outside the editor and verify two-eye output; reject a desktop virtual-screen-only result. Repeat desktop launch with headset absent, USB disconnected, wrong active runtime and stopped Link service. Expected: actionable status, usable paused desktop fallback, no crash/hang, no automatic global runtime/firewall changes. Verify flight/weather/scenery offline after vendor setup. Record any setup/account requirement separately; a different headset or wireless path cannot pass this fixture.

## V-VRPOSE

At a stable known aircraft state, look/lean in all six directions and translate within the seated reach envelope; record tracked and rendered transforms plus unchanged normalized flight commands and solver state. Verify per-eye signs, scale bar within 1% world-transform error, runtime eye offsets, tracking validity and predicted pose timing. Recenter with the aircraft banked and after origin rebase/reference-space change: aircraft state remains unchanged and seated forward/height are correct. Press desktop M/I/J/K/L/Q/A in VR; they must not rotate tracked view, change optical FOV/IPD/world scale or steer. Inspect geometry penetration fade without camera displacement. Compare stereo head motion in the headset, not only a mirror screenshot. Tracking injections supplement, never replace, physical head movement.

## V-VRPLAY

Wear the physical Quest 3S and use the attached joystick to select mission, prepare, Fly, pause, recenter, open/edit weather, lock/acquire enemy, fire genuine hits, restart/free-flight and exit without removing the headset for normal interaction. Separately test any optional Touch ray path. Inspect both eyes at >=19 cockpit poses plus lean/motion, direct/edge/away sun, night, rain/snow, city/terrain/traffic and active tracers. Check readable instruments, depth-stable menus, registered target marker/HUD and no one-eye artifacts or cockpit overlays. Human reviewer records binocular comfort and disclosure of approximate collimation.

While flying/holding trigger, independently remove/sleep headset, lose tracking, open runtime overlay, unplug USB, restart Link/runtime, lose controller and change audio endpoint. Expected: pause on detected event within the next game tick, independent reasons, neutral commands, responsive compositor/head tracking where valid, no phantom shots or auto-resume. Recover to valid PAUSED_READY or documented safe restart; require explicit Fly and trigger release. Run desktop controls afterward to catch XR-mode leakage. Keep native/action-handler tests and physical wearer/controller results distinct.

## V-VRPERF

On the RTX 5060 Laptop/8 GB and 32 GB RAM, record physical wired Quest 3S, actual negotiated refresh, per-eye render resolution, Link encoding settings where exposed, quality/AA/lighting profile, power/thermal state and runtime/driver revisions. Run 60 minutes through dense Boston/Logan, low-altitude streaming, traffic, combat, frequent head movement, sunlight, rain and snow. Keep warm-up data separate. At supported 72 Hz target CPU/GPU p95 each <=12.5 ms and p99 each <=13.89 ms; optional 90 Hz uses <=10.0/11.11 ms. Require <1% missed app frames and at most two consecutive misses on the fixed warmed route. Record compositor misses/reprojection/ASW independently; half-rate application rendering is a separate fallback, not a native pass.

Capture memory trends, cable stability/charging, transport latency/dropouts and compression/legibility artifacts. End-to-end latency threshold/instrumentation and certified quality/encode profile remain D-010 TBR; missing counters are unavailable, never zero. Run a diagnostic reprojection profile separately if supported. Physical hardware absence, only a desktop benchmark, only editor preview or unrecorded ASW state cannot satisfy this procedure. Do not promote VR parents until physical functional and comfort/performance evidence matches the exact package.

## V-MARINE

Setup: exact packaged Windows build, marine dataset/model/source hashes, Boston/Logan start, fixed seed/weather/time and current saved joystick calibration. First audit berth and route geometry against credited sources and existing water/height masks. Inject invalid land-crossing routes, duplicate IDs, unavailable water levels, missing models, too-small berth and conflicting spawn footprints; require bounded disable/hold and a usable flight session.

Render the docked cruise ship from Logan departure, both sides/bow/stern, waterline, low flyby, overhead and distance LODs. Verify model scale/curvature, materials, no pier/land intersections, no inappropriate propulsion wake and at least8additional background craft with4moving in the default scene. Capture60seconds of actual vessel pose/speed/route progress, wake turns/stops, traffic conflict/yield and stream-out/reentry; reject static placeholders, visible teleports, grounding or hull overlap. Repeat pause/resume/reset/focus/Link-loss and offline launches; verify frozen clocks and unchanged pilot controls/calibration/combat state.

Inspect day/sun/away/night, calm/windy, wake/shore contact, LOD handoff and consecutive frames for shimmer/brightness flashes. Record navigation-light orientation and bounded bloom. Vessel reflections remain unsupported unless MARINE-12 has separate actual rendered coverage/fallback and temporal evidence. Run same-code/data/settings120second moving Boston flight with background marine off/on, report warm/startup CPU/GPU/DXGI/memory and entity/LOD counts against marine budgets; run30minute continuity/leak soak. Perform actual USB input ownership/release checks and preserve calibration. Physical Quest acceptance requires wearer/controller/head-motion and compositor evidence for the exact new package; emulated desktop settings cannot pass it. Save independent results for geography, model appearance, motion, wakes, performance and device acceptance.
