# Implementation contract and milestone plan

Keep the existing Unreal runtime unless a documented licensing/integration decision replaces it. FlightGear's subsystem taxonomy is a useful decomposition, not a requirement to duplicate its engine. Existing JSBSim is authoritative for player aircraft; scenery and camera consume state, while controls issue normalized commands. A service can be described as implemented only after normal player actions reach real state changes.

## Boundaries and contracts

| Boundary | Required contract | Migration |
|---|---|---|
| Scenario â†’ runtime | Versioned aircraft/start position/route/weather/faults/seed/configuration | Preserve reset IDs; add configuration schema rather than more independent CLI flags |
| Input â†’ aircraft | Named actions; per-device mapping; sampled time/finite/range validation; button edges | Preserve worker polling, pickup, focus loss and explicit calibration |
| Solver â†’ renderer | SI internal state, explicit presentation units; timestamp/sequence/reset ID; coordinate frame | Keep sender checks; introduce geodetic/ECEF authority before large-region extension |
| Aircraft â†’ instruments | Actual state + validity/power/failure flags, not display-only values | Extract instruments from monolithic panel atlas into tested bindings |
| Route/nav â†’ guidance | Database cycle, typed legs/stations, validity and capture modes | Do not convert steering by direct actor transforms into autopilot |
| Geodata â†’ runtime | Source hash/license/date/CRS/vertical datum/coverage/resolution; validated tile schema | Retain old MA pack; new region version does not overwrite it until verified |
| Streamer â†’ scene | Immutable prepared geometry; versioned handoff/cancellation; bounded game-thread commits | Preserve old tile until replacement is ready; prevent stale post-rebase results |
| World â†’ traffic/AI | Road/runway/terrain authority and clock; bounded entity lifecycle | Combat AI remains a game system, distinct from player six-DOF evidence |
| Recorder â†’ playback | State/events/seeds/version/hash, independent playback clock | Scrubbing must not mutate live solver or network sessions |
| UI â†’ lifecycle | Clearly paused/running/retrying; no hidden resume while editing | Keep Fly/Pause/Exit and free cursor, add explicit health and failure explanation |

Data authoring may use Python; realtime physics stays in compiled solver/native runtime. Avoid introducing a second physics authority. Numeric comparisons use absolute+relative tolerances and configuration metadata. Runtime network use stays loopback unless user explicitly enables online mode.

## Milestones and release gates

| Milestone | Deliverable | Gate |
|---|---|---|
| M0 | Versioned reference evidence, package/source/data inventory, gaps | Pin stable source/data/aircraft revision; preserve known-good executable and old reports |
| M1 | Regional coverage manifest, datum/geodesy, Boston slice | Coverage no-data accounting, ECEF roundtrips, deterministic tile lookup/rebase and source holdouts |
| M2 | Player flight/ground/airport integration | Taxi/takeoff/cruise/approach/landing on measured surfaces and cross-border streaming |
| M3 | F-16 systems and cockpit workflow | Cold startâ†’taxiâ†’takeoffâ†’shutdown; click actions affect power/systems; reference-matched render QA |
| M4 | Navigation and guidance | Tune/identify/intercept/approach plus flight plan and mode/failure tests |
| M5 | Regional world, weather, traffic and retained combat | All-state route matrix, source-aware surface/atmosphere effects, AI movement and real input test pilot |
| M6 | Replay/authoring/optional networking and multi-view | Save/replay state equivalence; actual two-client and multi-view tests where applicable |
| M7 | Complete requirement acceptance | Every required ID CHECKED, no unexplained skips, performance/long-route soak and honest limitation report |

Each work unit lists target IDs, owned files, implementation, unit/integration/player acceptance evidence, package identity, observed failures and next action. Update STATUS.json after evidence, never from intention. Regenerate the human matrix from requirements.json after edits to avoid divergence.

## Reference observation harness

Install FlightGear separately from the game and use isolated settings/output folders. Record engine build, aircraft/add-on version, scenery/nav cycle and scenario. Capture startup selection, controls/calibration, cockpit interaction, cold start, taxi, takeoff, wind/approach, navigation, autopilot, replay, traffic/ATC and network cases. For each, record observable inputs/outputs, source paths used to explain behavior and limits. A screenshot of a menu or a source filename is category evidence, not proof that the feature works. No full-install or exhaustive reverse-engineering result exists yet.

Do not download a worldwide scenery archive or all aircraft without an estimated size/license manifest and a targeted need. New regional packs should be incrementally acquired and recover from interruption. Use bounded background work and meaningful status updates; after each passing work unit continue to the next dependency, but never announce complete parity before M7.

## MVR — Quest 3S wired USB Link delivery

A user-requested extension added 13 December 2026; all 20 VR parents remain OPEN. Dependencies: the preserved Windows package, valid lifecycle/actions and the D-010 runtime/cable/plugin decision. Follow Specifications/VR-QUEST-LINK.md and ICD-09: confirm Meta OpenXR/USB setup, implement isolated opt-in XR boot and seated camera, then stereo cockpit/HUD/effects, VR menus/joystick/audio, recovery and dedicated quality profiling. Gate on physical Quest 3S packaged functional/comfort evidence plus the hour-long wired performance run. Existing desktop controls must continue to pass. Do not treat desktop FPS, editor preview or a headset virtual desktop as VR acceptance.
