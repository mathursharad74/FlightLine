# System-level requirements

These requirements constrain the entire simulator. Detailed subsystem behavior refines them; it does not weaken them. Verification IDs refer to `VERIFICATION.md`.

| ID | System obligation | Verification |
|---|---|---|
| SYS-001 | The Windows package shall start without the editor or system Python and shall display readiness, selected aircraft, start location and unavailable dependencies. | V-LIFE |
| SYS-002 | Local flying shall work with internet/LAN unavailable; optional services shall not block initialization, pause, reset or exit. | V-OFFLINE |
| SYS-003 | Every aircraft instance shall have one authoritative dynamics state; cameras, UI, scenery and replay shall not overwrite live flight pose. | V-STATE |
| SYS-004 | Starting a sortie shall finish PAUSED_READY; only an explicit resume action with all readiness guards true may enter RUNNING. | V-LIFE |
| SYS-005 | Focus loss, stale controlling input, solver loss and blocking menus shall stop flight advancement and expose a reason; recovery shall not automatically resume. | V-FAULT |
| SYS-006 | Controls shall normalize multiple devices through named actions with source identity, calibration, monotonic sample time and deterministic arbitration. | V-INPUT |
| SYS-007 | Looking, leaning, zooming and manipulating menus shall not create flight control commands; cursor release and visible Exit shall remain usable. | V-INPUT |
| SYS-008 | Invalid or stale external state shall be rejected without applying any part of the invalid frame to aircraft pose or instruments. | V-PROTOCOL |
| SYS-009 | Reset/retry shall isolate generations; delayed responses from an earlier sortie/backend shall not change the current sortie. | V-PROTOCOL |
| SYS-010 | Position, attitude, velocity and weather interfaces shall declare units, frame, datum, time and validity. Display conversions shall happen at presentation boundaries. | V-GEODESY |
| SYS-011 | The modeled region shall cover complete MA, NY, VT, CT, RI and NH land/islands, with Boston/KBOS receiving the highest authored detail tier. | V-COVERAGE |
| SYS-012 | Terrain/airport physics and rendered surfaces shall resolve from a common versioned surface authority; no-data shall remain distinguishable from zero elevation. | V-SURFACE |
| SYS-013 | Scenery streaming shall preserve collision and usable visuals during tile/LOD/origin transitions, with bounded commit work and explicit fallback state. | V-STREAM |
| SYS-014 | Aircraft systems shall causally drive instruments, warnings, animation and sound; decorative components shall not be presented as functional avionics. | V-SYSTEMS |
| SYS-015 | The aircraft selection shall identify configuration, supported systems, mass/CG, model provenance and limitations; no universal handling claim shall substitute for configuration-specific tests. | V-FDM |
| SYS-016 | Navigation and guidance shall use a versioned database and consistent true/magnetic reference; mode annunciations shall reflect real control authority. | V-NAV |
| SYS-017 | Atmospheric state used for forces, precipitation motion and environmental presentation shall share location/time/seed; unsupported icing/surface physics shall be declared. | V-WEATHER |
| SYS-018 | Traffic and combat entities shall have stable identities and bounded lifecycles; pause/reset/streaming shall not duplicate or silently teleport active entities. | V-TRAFFIC |
| SYS-019 | Guns-only combat shall retain a nearby clean F-16, detectable contact, head-independent world target marker, physically integrated rounds and explicit victory/defeat. | V-COMBAT |
| SYS-020 | Replay and recordings shall be isolated from live control authority and include sufficient version/state/event identity to explain reproducibility limits. | V-REPLAY |
| SYS-021 | Time scaling and pause shall advance all simulation-domain consumers consistently; wall-clock UI, device polling and health monitoring shall remain responsive. | V-STATE |
| SYS-022 | The release shall meet the declared moving-flight frame-time and memory gates on recorded target hardware/settings, not inferred from a stationary FPS result. | V-PERF |
| SYS-023 | Every asset/code/data dependency shall retain source, version, hash, rights and required attribution; incompatible imports shall not enter a distributable package. | V-PACKAGE |
| SYS-024 | New functionality shall expose diagnosable state and test hooks that exercise normal action handlers, without giving test pilots direct pose or hit authority. | V-PLAYER |
| SYS-025 | Optional network/multi-display modes shall be separately enabled, version negotiated and testable; offline launch shall open no unintended remote listener. | V-NETWORK |
| SYS-026 | Each required parent criterion shall have design trace, verification procedure and fresh evidence before its status is CHECKED. An unimplemented class/platform/global feature remains an explicit parity gap. | V-TRACE |
| SYS-027 | The Windows package shall support explicit immersive Quest 3S PC-VR over USB Meta Link through a validated OpenXR runtime, while retaining the offline desktop mode and a safe unavailable-headset fallback. | V-VRSETUP |
| SYS-028 | Runtime-tracked six-DOF head/eye transforms, seated calibration and recentering shall remain independent of authoritative flight dynamics, physical world scale and desktop camera bindings. | V-VRPOSE |
| SYS-029 | Stereo cockpit, HUD/target cues, effects, menus, audio and joystick workflows shall remain usable in the physical headset; tracking/focus/Link loss shall pause safely without automatic resume or held-trigger firing. | V-VRPLAY |
| SYS-030 | VR acceptance shall use actual wired Quest 3S hardware, negotiated refresh/render settings, compositor and application timing, Link diagnostics and an hour-long mixed-flight test; desktop FPS shall not substitute for VR evidence. | V-VRPERF |

| SYS-031 | The offline Boston scene shall include a geographically placed docked cruise ship and bounded, reproducible moving harbor traffic with stable water contact, wakes, lifecycle behavior and measured rendering performance. | V-MARINE |

## Lifecycle state machine

States are mutually exclusive. Track secondary reasons separately (e.g. INPUT_LOST, FOCUS_LOST, MENU, USER_PAUSE); closing one reason does not clear another. `ready` means valid reset acknowledged, solver state fresh, required local data usable and selected aircraft initialized. On any retry/reset set `ready=false` before publishing UI state.

| From | Event / guard | To | Required actions |
|---|---|---|---|
| STOPPED | Launch valid configuration | INITIALIZING | Open isolated session; start backend and required local data load; cursor free |
| INITIALIZING | Dependencies loaded and valid reset acknowledgment | PAUSED_READY | Commit initial state once; neutralize transient inputs; show Fly |
| INITIALIZING | Dependency failure or 15 s startup deadline | DEGRADED_PAUSED | Show missing component/retry; preserve app responsiveness |
| PAUSED_READY | Resume; focused; no menus/fault reasons; ready | RUNNING | Consume fresh commands; begin simulation advancement |
| RUNNING | User pause/focus loss/input stale/menu | PAUSED_READY | Clear flight axes/trigger; keep heartbeat; release capture; latch pause reason |
| Any active state | Solver error/nonfinite/timeout | DEGRADED_PAUSED | Reject invalid frame; freeze last valid pose; clear trigger/authority; explain failure |
| DEGRADED_PAUSED | Retry explicitly requested | RESETTING | Stop only owned backend; new session generation; clear previous commands |
| RUNNING or PAUSED_READY | Airborne/runway reset | RESETTING | Pause; stop encounter; create new reset generation and requested initial state |
| RESETTING | Matching valid state acknowledgment | PAUSED_READY | Adopt solver trim/power and reset camera; no automatic resume |
| PAUSED_READY | Open playback with valid recording | REPLAY | Live solver remains paused; detach playback view/state authority |
| REPLAY | Close playback | PAUSED_READY | Restore live-state view; neutral commands; no implied resume |
| Any | Exit | EXITING | Stop command production; request backend shutdown, drain captures/save and release device ownership |
| EXITING | Cleanup complete or3s deadline | STOPPED | Terminate only still-running owned backend if necessary; report cleanup failure |

TARGET timeouts are wall-clock. Solver stale threshold is3s; input stale threshold250ms. Output status refresh≤100ms after state transition under normal load; input pause/suppression occurs within next game tick after detection. At low frame rates log latency rather than pretending the bound held. Paused scenery workers may complete; they must not advance aircraft, traffic or projectile simulation.

## Modes and authority

Free flight and dogfight are scenario modes, not new dynamics solvers. Aircraft configuration supports cold/running/runway/airborne starts explicitly. Assistance is opt-in and separately annunciated from aircraft autopilot. Multiplayer uses remote entity state only; it cannot take local input authority without an explicit configured ownership transfer. Reference-only features such as rotorcraft, carrier operations and spacecraft require their own capability configurations before being selectable.
