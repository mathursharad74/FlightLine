# Flightline — game design and software architecture

Source-based design snapshot: 19 December 2026. This document describes the existing simulator and its implementation boundaries. Proposed improvements are explicitly marked. Diagrams show logical relationships; component ticks are scheduled by Unreal and are not all called in the order shown.

## 1. Game concept and current scope

Flightline is an offline Windows flight simulator centered on Boston/Logan, with an F-16-inspired player aircraft, free flight, a nearby guns-only adversary, regional scenery, adjustable weather, joystick control, and optional Quest 3S PC-VR through wired Meta Link/OpenXR.

The aircraft is an approximation, not a certified or exact production-block F-16. FlightGear supplies a feature taxonomy and requirements reference; Flightline is not a complete recreation of FlightGear. Historical Cessna 170B dynamics and Cessna 172 cockpit work remain in parts of the source, but the active player presentation is the fighter.

| Area | Current design |
|---|---|
| Runtime | Unreal Engine 5.8.3, C++, Direct3D 12 on Windows |
| Player flight dynamics | Compiled JSBSim 1.3.1, hosted by a separate portable Python process |
| Scenery coverage | MA, NY, VT, CT, RI, NH, Michigan, Ontario, Quebec; coverage/detail vary by source |
| Gameplay | Free flight and a close-range, guns-only F-16-inspired encounter; no missiles |
| Navigation guides | Logan to Mount Washington, JFK, or Montreal; fixed 5,000 ft MSL gates; destination and next-gate distances |
| Controls | Logitech Extreme 3D Pro, keyboard fallback, independent camera look, VR head tracking |
| Weather | Adjustable offline wind, gusts, turbulence, precipitation, visibility, temperature, pressure and clouds |
| Fuel | Unlimited fuel retained |
| Connectivity | No online scenery or weather dependency; local solver IPC uses loopback UDP |

### Release versus source

The current playable package is `WindowsBuild-VR-Candidate/Flightline.exe` with its adjacent folders. Its inner executable has SHA-256 `aaf337a35ed9358441955610c18af87b95ab546d46d815b99de5323f9aacd241`. It contains the 5,000-foot guides.

The historical, unpromoted VR performance experiment, SHA-256 `9463c58214d9318e6e348ea9492c401843ae44c9c7e94f9b8feec9e5ef805afa`, is **not promoted**. Its lower-cost Performance preset and additional timing counter passed 45 native tests, but moving-flight stalls and headset focus loss remain unresolved. Source changes do not change an already packaged executable.

The last regular VR launch used the playable executable with temporary 55% primary / 75% secondary render-scale overrides. That launch is not a permanent release or evidence that tearing is fixed.

## 2. System architecture

The player aircraft has one physics authority: JSBSim. Unreal gathers inputs, sends commands, validates returned state, and renders the result. Camera movement does not write aircraft attitude. Enemy AI and projectile motion are separate game simulations.

```mermaid
flowchart LR
    Input[Joystick and keyboard] --> Pawn[AFlightlinePawn]
    XR[Quest Link / OpenXR] --> View[Independent pilot camera]
    Pawn -->|commands: loopback JSON UDP| Bridge[Python backend.py]
    Bridge --> Solver[Compiled JSBSim]
    Solver --> Bridge
    Bridge -->|validated telemetry| Pawn
    Pawn --> Cockpit[Cockpit and HUD]
    Pawn --> Combat[Dogfight / projectile simulation]
    Pawn --> Audio[Procedural aircraft audio]
    Data[Local scenery files] --> Workers[Background preparation]
    Workers --> World[Terrain, cities, roads and airports]
    Pawn -->|position / weather / pause| World
    Pawn --> View
    View --> Render[Unreal renderer / RTX GPU]
    World --> Render
    Cockpit --> Render
    Combat --> Render
    Render --> Output[Desktop mirror / OpenXR compositor]
```

### Authority and responsibility

| State | Authority | Consumers |
|---|---|---|
| Player position, velocity, attitude, engine and control surfaces | JSBSim `Aircraft` | Pawn transform, cockpit, audio, combat inheritance, scenery planning |
| Normalized control intent and pause/menu state | `AFlightlinePawn` | Solver commands, camera/UI, gameplay gating |
| Physical device sample | `FFlightlineJoystickWorker` | `UFlightlineJoystick`, input mapping |
| Enemy path, health and rounds | `FFlightlineDuel` / `UFlightlineDogfight` | Radar, targeting cues, enemy model, tracers |
| Terrain and building source data | Local validated scenery datasets | Prepared runtime geometry and sampling |
| Head pose | OpenXR runtime | Pilot camera only |
| User preferences | `FFlightlineSessionSettings` and engine settings | Subsequent sessions; not a physics replay |

### Threading model and cross-thread handoffs

Thread ownership is separate from class ownership. Most Flightline components tick on Unreal's game thread; creating many components does not give each one its own thread. Scenery preparation uses Unreal's shared worker pool. The joystick has a dedicated polling thread, and JSBSim runs synchronously inside the separate Python process.

```mermaid
flowchart TD
    subgraph GameProcess[Flightline Unreal process]
        Joy[Dedicated FlightlineJoystickUSB thread: WinMM polling]
        Sample[Latest sample and calibration centers: FCriticalSection]
        GT[Game thread: input, solver IPC, actor state, menus, AI and scene commits]
        Pool[Shared worker pool: terrain, cities, roads, traffic, vegetation and map preparation]
        Future[TFuture readiness and prepared data handoff]
        Params[Atomic audio parameters and pending gun pulse]
        Audio[Engine audio render callback: synthesizer and PCM generation]
        RT[Engine render thread: scene and render-command processing]
        RHI[Engine RHI submission path: D3D12 commands and resource work]
        Joy --> Sample --> GT
        GT -->|schedule async preparation| Pool
        Pool --> Future -->|consume ready result| GT
        GT --> Params --> Audio
        GT -->|scene updates and render commands| RT --> RHI
    end
    subgraph SolverProcess[Separate portable Python process]
        Loop[backend.py serve loop: commands, pause/reset and target 120 Hz scheduling]
        JSB[Compiled JSBSim called synchronously by the loop]
        Loop --> JSB --> Loop
    end
    GT <-->|nonblocking loopback JSON UDP| Loop
    RHI --> GPU[RTX GPU: asynchronous rendering and uploads]
    GPU --> XR[External Meta / OpenXR compositor and Link delivery]
    XR -->|head pose and readiness through engine XR APIs| GT
```

| Execution context | Work owned there | Handoff / synchronization |
|---|---|---|
| Unreal game thread | Pawn/component ticks, input arbitration, nonblocking UDP send/receive, telemetry application, camera/menu state, enemy AI, projectile stepping, scene object creation/registration and retirement | Reads device snapshot under a short mutex; checks futures; publishes scene/render work and audio scalars |
| `FlightlineJoystickUSB` dedicated `FRunnableThread` | WinMM device discovery and approximately 100 Hz polling; normalizes physical axes | `FCriticalSection` protects the latest sample, last-success timestamp and center values; an atomic quit flag controls shutdown; worker is joined on teardown |
| Unreal shared thread pool | File reading/decoding and preparation for regional terrain, cities, roads, traffic, vegetation and minimap; some prepared-buffer destruction | `Async(EAsyncExecution::ThreadPool, ...)`, `TFuture` readiness, and prepared/shared data; no dedicated thread per scenery component |
| Engine audio render callback | `OnGeneratePCMAudio` and `FFlightlineAudioSynth` state | Relaxed atomic scalar loads/stores and a pending-pulse exchange; PCM generation does not acquire the joystick mutex or wait for scenery |
| Unreal render thread | Engine processing of scene updates, render-target work and render commands | Engine-managed commands and scene proxies; project component code does not create its own render thread |
| Unreal RHI submission path | Engine/D3D12 command submission and resource work | Engine command queues/fences; actual thread/task configuration is controlled by Unreal and the launch configuration |
| RTX GPU | Rasterization, materials, temporal reconstruction, texture/resource operations | Asynchronous command execution; CPU/GPU synchronization or uploads can still stall delivery |
| Separate Python/JSBSim process | Nonblocking UDP service loop, control application, physics stepping and telemetry serialization | Loopback datagrams; `Aircraft.step()` invokes JSBSim synchronously, not a separately created project physics thread |
| Meta/OpenXR runtime and compositor | Headset session, tracking/focus observations and final headset delivery | Engine XR APIs/composition; these external runtime threads are not owned or scheduled by Flightline |

**Important scheduling limits:** ordinary `Pending.IsReady()` checks avoid waiting for unfinished scenery futures, but synchronous reset/priming paths such as regional `PrimeAt` can wait or prepare data synchronously. Game-thread component commits still perform resource creation and registration. A single expensive commit, render-thread resource operation, blocking reset, allocation/collection event or driver wait can stall a frame even when most preparation is off-thread.

The audio atomics are independent scalar controls, not an atomic multi-field telemetry snapshot. The latest joystick sample is a mutex-protected snapshot. UDP packets are process-boundary messages rather than shared-memory synchronization. The game/render/RHI arrows describe engine responsibilities, not a guarantee of one-to-one OS-thread scheduling in every configuration.

When diagnosing stutter, measure worker preparation latency, game-thread commit cost, render/RHI timing, GPU execution and XR delivery separately. A long preparation task is not automatically a long game-thread frame, and a game-thread timing counter can include pacing or synchronization waits. No fixed thread count or hard real-time guarantee is claimed.

## 3. Class hierarchy

Unreal inheritance supplies lifecycle, ticking, rendering and serialization. Flightline mainly extends the game through actor components rather than a deep aircraft inheritance tree.

```mermaid
classDiagram
    AGameModeBase <|-- AFlightlineGameMode
    APawn <|-- AFlightlinePawn
    AHUD <|-- AFlightlineDuelHUD
    UActorComponent <|-- UFlightlineJoystick
    UActorComponent <|-- UFlightlineCockpit
    UActorComponent <|-- UFlightlineDogfight
    UActorComponent <|-- UFlightlineRegionalTerrain
    UActorComponent <|-- UFlightlineCityScenery
    UActorComponent <|-- UFlightlineWeather
    UActorComponent <|-- UFlightlineAircraftAudio
    UActorComponent <|-- UFlightlineRouteGuides
    UActorComponent <|-- UFlightlineValidationDriver
    UStereoLayerComponent <|-- UFlightlineVRLayer
    USoundWaveProcedural <|-- UFlightlineAircraftSoundWave
    AFlightlineGameMode --> AFlightlinePawn : DefaultPawnClass
    AFlightlineGameMode --> AFlightlineDuelHUD : HUDClass
```

The diagram selects the principal classes. The complete source-level inventory is below; all 19 `UFlightline...` entries whose base is `UActorComponent` are peer components, not subclasses of each other.

| Class | Base | Responsibility |
|---|---|---|
| `AFlightlineGameMode` | `AGameModeBase` | Chooses player pawn and HUD classes |
| `AFlightlinePawn` | `APawn` | Aircraft orchestration, solver lifecycle/IPC, input ownership, camera, menus, session and VR state |
| `AFlightlineDuelHUD` | `AHUD` | Desktop combat cues, map and route-guide overlay |
| `UFlightlineJoystick` | `UActorComponent` | Owns the device polling worker and exposes validated samples/calibration |
| `UFlightlineCockpit` | `UActorComponent` | Builds cockpit geometry and updates instruments, fighter HUD and stick animation |
| `UFlightlineDogfight` | `UActorComponent` | Owns encounter state, opponent actor, radar tracking, lock and world tracers |
| `UFlightlineTerrainElevation` | `UActorComponent` | Terrain height lookup and source elevation support |
| `UFlightlineTerrainScenery` | `UActorComponent` | Existing local terrain/imagery rendering, ground sampling and regional handoff |
| `UFlightlineRegionalTerrain` | `UActorComponent` | Regional height/imagery/coast tile planning, async preparation, mesh commits and terrain sampling |
| `UFlightlineCityScenery` | `UActorComponent` | Mapped buildings, settlement catalogue, geometry preparation and density adjustment |
| `UFlightlineRoadSurface` | `UActorComponent` | Mapped road surfaces and bridge-related road elevation support |
| `UFlightlineRoadTraffic` | `UActorComponent` | Moving cars on the road network; pause propagation and instanced rendering |
| `UFlightlineAirports` | `UActorComponent` | Regional airport catalogue, surfaces and lighting/locator fixtures |
| `UFlightlineRunwayLights` | `UActorComponent` | Existing runway-light subsystem alongside regional airport fixtures |
| `UFlightlineVegetation` | `UActorComponent` | Trees, bushes and grass with instanced geometry and ground sampling |
| `UFlightlineWeather` | `UActorComponent` | Visible precipitation, clouds, fog, weather audio and wetness callbacks |
| `UFlightlineWaterAppearance` | `UActorComponent` | Water material parameters, wind direction and pause-aware animation clock |
| `UFlightlineLandmarks` | `UActorComponent` | Mountain/stadium/place labels |
| `UFlightlineRouteGuides` | `UActorComponent` | Cruise gates, active destination, bearing, ground range and next-gate range |
| `UFlightlineMiniMap` | `UActorComponent` | Offline tile cache and position/heading map drawing |
| `UFlightlineAircraftAudio` | `UActorComponent` | Publishes aircraft telemetry to procedural sound generation |
| `UFlightlineValidationDriver` | `UActorComponent` | Explicit diagnostic captures, automated flights and performance fixtures |
| `UFlightlineVRLayer` | `UStereoLayerComponent` | Headset menu layer |
| `UFlightlineAircraftSoundWave` | `USoundWaveProcedural` | PCM callback and atomic handoff to the audio synthesizer |

### Composition and data objects

```mermaid
classDiagram
    AFlightlinePawn *-- UFlightlineJoystick
    AFlightlinePawn *-- UFlightlineCockpit
    AFlightlinePawn *-- UFlightlineDogfight
    AFlightlinePawn *-- UFlightlineRegionalTerrain
    AFlightlinePawn *-- UFlightlineCityScenery
    AFlightlinePawn *-- UFlightlineRouteGuides
    AFlightlinePawn *-- UFlightlineAircraftAudio
    AFlightlinePawn *-- UFlightlineWeather
    AFlightlinePawn *-- UFlightlineMiniMap
    AFlightlinePawn *-- UFlightlineValidationDriver
    UFlightlineJoystick --> FFlightlineJoystickWorker : shared worker
    FFlightlineJoystickWorker --> FFlightlineJoystickSample : produces
    UFlightlineDogfight *-- FFlightlineDuel
    FFlightlineDuel *-- FShot
    UFlightlineAircraftAudio --> UFlightlineAircraftSoundWave
    UFlightlineAircraftSoundWave *-- FFlightlineAudioSynth
    UFlightlineCityScenery *-- FFlightlineDensityBudget
    AFlightlinePawn --> FFlightlineSessionSettings : saves preferences
```

`FFlightlineJoystickWorker` implements `FRunnable` and polls WinMM on its own thread. `FFlightlineJoystickMapping`, `FFlightlineVRState`, `FFlightlineDensityBudget` and `FFlightlineSessionSettings` contain focused logic that native automation can exercise independently. `FlightlineGeo`, `FlightlineGlobalGeo`, `FlightlineEnemyF16` and `FlightlineMountainNavigation` are namespaces, not UObject subclasses. Python `Aircraft` is a class in another process, not an Unreal component.

### Camera hierarchy

```text
AFlightlinePawn
└── AircraftBody (RootComponent; solver-driven world transform)
    └── IndependentHeadMount (pilot seat offset, desktop look/lean)
        └── PilotCamera (desktop view or HMD-locked VR view)
            └── HeadsetMenu (runtime stereo layer attachment)
```

Other components are owned by the pawn, but ownership does not imply that every component is attached as a scene-transform child. Some scene objects use absolute coordinates. Names such as `C170Cockpit` and `MontrealRouteGuides` are retained subobject identifiers; they do not describe the current aircraft or the only available route.

## 4. Startup, simulation and shutdown

```mermaid
flowchart TD
    Boot[Launch Windows package] --> Mode[GameMode selects Pawn and HUD]
    Mode --> Init[Create components, load assets/preferences]
    Init --> Solver[Bind loopback socket and launch solver process]
    Init --> XR[Optional OpenXR initialization]
    Solver --> Reset[Send reset request with reset ID]
    Reset --> Check{Valid matching telemetry?}
    Check -->|No| Paused[Remain paused; show status / retry]
    Check -->|Yes| Ready[Ready and paused]
    Ready --> Fly{Player resumes and input is allowed?}
    Fly -->|Yes| Frame[Frame input and command processing]
    Frame --> Physics[JSBSim fixed-step integration]
    Physics --> State[Newest valid telemetry drives presentation]
    State --> Frame
    Frame -->|focus, device or solver fault| Paused
    Ready --> Exit[Exit requested]
    Frame --> Exit
    Exit --> Stop[Restore VR overrides, release UI, send shutdown, stop owned solver]
```

### Per-frame responsibilities

`AFlightlinePawn::Tick` drains at most 64 pending telemetry packets, rejects packets over 16 KiB, checks the loopback sender and expected solver port, and applies only the newest accepted payload once per rendered frame. It then updates VR readiness, polls the latest joystick sample, resolves axis ownership, updates camera targets, checks solver health, updates combat/weather/pause consumers, sends controls, and publishes cockpit state.

This is the pawn's ordering, not a promise that every scene component executes serially afterward. Unreal component scheduling and tick prerequisites still apply.

```mermaid
sequenceDiagram
    participant Device as Joystick worker
    participant Pawn as Unreal pawn tick
    participant Bridge as Python bridge
    participant FDM as JSBSim
    participant View as Cockpit / world / audio
    Device-->>Pawn: latest timestamped sample
    Pawn->>Pawn: focus/menu/device checks and axis ownership
    Pawn->>Bridge: normalized controls, weather, paused flag
    loop Target 120 Hz solver clock
        Bridge->>FDM: apply controls; step only when unpaused
        FDM-->>Bridge: aircraft state
        Bridge-->>Pawn: telemetry plus reset acknowledgement
    end
    Pawn->>Pawn: sender, reset-ID and finite-value checks
    Pawn->>View: accepted state, transform, instruments, surfaces
```

The backend uses `DT = 1/120`. This is a target fixed integration step, not a guarantee of real-time delivery under overload. The Python scheduler does not reconstruct an arbitrarily long backlog: if it falls more than 0.2 seconds behind, it resets its scheduling deadline. The render loop sends at most once per frame when its send interval elapses; a 120 Hz command threshold cannot make a 36 FPS render loop deliver 120 fresh input samples per second.

### IPC contract

| Direction | Main fields | Validation / behavior |
|---|---|---|
| Unreal → bridge | elevator, aileron, rudder, throttle, trim, flaps/manual mode, gear, speedbrake, brake, paused, weather | Normalized/ranged controls; reset and shutdown are explicit actions |
| Reset request | reset ID, start/configuration fields | Pawn retains a pending request until matching acknowledgement; retries use a slower send interval |
| Bridge → Unreal | position, attitude, IAS, vertical speed, N2-compatible engine data, fuel, flap/surface states, Mach, load, density, wind, solver time | Required finite fields and matching `last_reset_id`; invalid data freezes flight and reports status |
| Lifecycle | process health and packet age | Pawn pauses on exited solver or more than 3 seconds without accepted state; backend exits after prolonged command inactivity |

The Unreal socket binds an ephemeral port on `127.0.0.1`. The solver destination is selected from the game process ID; the Python socket also binds only `127.0.0.1`. This is local IPC, not multiplayer. Sender filtering is not cryptographic authentication, and the current telemetry contract does not provide a complete sequenced replay protocol.

### Coordinates and units

| Boundary | Convention |
|---|---|
| JSBSim internals | Model properties include imperial units; bridge explicitly converts presentation fields |
| Bridge position | `x = east`, `y = up`, `z = south`, metres |
| Unreal world | `(X, Y, Z) = (-z, x, y) × 100` = north/east/up centimetres |
| Attitude | Bridge radians; pawn converts pitch directly and negates bridge yaw/roll; regional grid heading may replace true heading for world rotation |
| HUD | IAS in knots, altitude in feet, vertical speed in ft/min, route range in nautical miles |
| Regional geography | WGS84 projection helpers and source-aware terrain data; datum differences remain explicit |

`FlightlineGlobalGeo` contains ECEF/local-frame foundations using ellipsoidal heights. Its existence does not activate a global renderer or convert orthometric source DEM heights automatically. A national expansion must not stretch the Boston chart or treat NAVD88/CGVD28 heights as ellipsoidal heights without conversion.

## 5. Input and aircraft control design

```mermaid
flowchart TD
    USB[WinMM device polling worker] --> Sample[Sample: axes, buttons, age and identity]
    Sample --> Valid{Supported, connected, finite and fresh?}
    Valid -->|No / connection lost| Safe[Neutral controls; pause on disconnect]
    Valid -->|Yes| Gate{Focus ready and menus closed?}
    Gate -->|No| Neutral[Neutral axes; disarm throttle pickup]
    Gate -->|Yes| Map[Map X/Y/twist and button edges]
    Map --> Own[Joystick exclusively owns primary axes]
    Keyboard[Keyboard flight axes] --> Fallback[Fallback only when joystick disconnected]
    Own --> Cmd[Aircraft command packet]
    Fallback --> Cmd
    Look[Mouse / look keys / HMD pose] --> Camera[HeadMount and pilot camera only]
```

The supported physical profile is Logitech vendor/product `046D:C215`. WinMM X/Y are centered roll/pitch; R is centered twist-to-rudder; Z is reversed for the throttle lever. Polling is approximately 100 Hz. Samples older than 0.25 seconds are rejected. A 7% centered deadzone is applied; roll and pitch use a 1.5 gain with saturation, while yaw retains its normalized twist range.

Connecting or reconnecting does not learn a new center. F9 calibration is explicit and paused-only. The center file is separate from ordinary preferences. Throttle pickup requires deliberate lever movement or matching the current commanded throttle, and menus/focus loss disarm pickup. A centered joystick cannot be overridden by a held keyboard roll/yaw key.

| Control | Action |
|---|---|
| Stick left/right, fore/aft | Aileron and elevator |
| Twist left/right | Rudder/yaw left/right |
| P | Fly/pause; in VR closes the menu before the pause action |
| Space | VR view recenter; desktop braking behavior is context-dependent |
| Q / A | Desktop zoom in / out; headset zoom is disabled |
| M; I/J/K/L or numpad | Desktop mouse-look toggle; direct look keys |
| G; F; Shift+F; B | Gear; cycle flap detents; retract flap detent; speedbrake |
| N / H | Cycle Mount Washington → JFK → Montreal; toggle route guides |
| F9 / F10 | Paused joystick centering; desktop/Quest VR switching |
| Joystick trigger | Gun in combat; brake outside combat |

Input sign/unit tests and solver response tests are distinct from a physical full-travel test. Both are necessary when diagnosing a device problem.

## 6. Cockpit, HUD, camera and audio

`UFlightlineCockpit` builds the fighter cabin from original runtime geometry/material assets and uses render targets for instrument faces and the fighter HUD. Telemetry updates mark faces/HUD dirty. Updates are throttled in component code rather than redrawing every display indiscriminately. Control-surface state animates the exterior ailerons/elevator, and control intent animates the pilot stick.

The cockpit is F-16-inspired; decorative geometry or labels must not be described as a fully simulated aircraft system. Avionics, electrical, hydraulic and failure workflows do not yet satisfy a full production-aircraft specification.

Desktop overlays belong to `AFlightlineDuelHUD`; VR uses the headset view, cockpit surfaces, a stereo menu layer and world-space combat cues. World projectile lines are depth-tested so they should be occluded by cockpit geometry rather than drawn over it as a 2D overlay. The separate experimental mountain-HUD render target is opt-in and is not the default lightweight route-guide implementation.

`UFlightlineAircraftAudio` passes telemetry to `UFlightlineAircraftSoundWave` through atomics. Its PCM callback owns `FFlightlineAudioSynth` state and generates original cabin/turbine/wind/gun sound at 48 kHz. It is procedural synthesis, not a measured F-16 acoustic recording or certified sound model. Audio generation is separated from scenery game-thread work.

## 7. Regional scenery and streaming

```mermaid
flowchart TD
    Move[Aircraft moves or selected start changes] --> Plan[Select wanted tiles and quality tiers]
    Plan --> Queue[Queue nearest missing / changed tiles]
    Queue --> Worker[Worker loads and validates local source data]
    Worker --> Prepare[Prepare immutable geometry, mips and masks]
    Prepare --> Current{Result still wanted at this quality?}
    Current -->|No| Discard[Discard stale work / retire staging]
    Current -->|Yes| Commit[Game thread creates a bounded scene chunk]
    Commit --> More{Replacement complete?}
    More -->|No| Commit
    More -->|Yes| Swap[Reveal replacement; hide old tile]
    Swap --> Retire[Retire old components over later ticks]
    Retire --> Plan
```

Regional terrain stores source heights, imagery, shoreline/coastal masks and source quality/error information. City tiles store mapped footprint/building records. Nearby geometry preserves source polygons/courtyards; farther tiers filter small buildings and use bounded instanced proxies where allowed. Density policy adjusts optional distant density using measured workload and cooldowns.

The current commit paths typically create one component/chunk per tick. This bounds the number of commits, **not a hard millisecond deadline**: a single resource upload, component registration or mesh creation can still stall. This limitation is important to the outstanding VR performance problem.

Roads, bridges and moving traffic use ground/road samplers. Vegetation uses ground/elevation sampling. Airport surfaces and fixtures consume airport data and terrain heights. Label and navigation components consume the same coordinate framework. Existing terrain is retained until replacements are ready where implemented; legacy and regional terrain coexist and require coverage-aware handoff.

### Offline authoring pipeline

`Tools/scenery.py` executes profile-driven, resumable stages:

```text
initialize → plan → airports → acquire → airfield_geometry → ground
→ airport_heights → bake → merge → visuals → audit → stage → build → validate
```

Profiles, source hashes, script/dependency identities, result manifests and acquisition/source metadata make work resumable without regenerating everything. Acquisition is a development-time operation. The packaged runtime reads local files and does not require a map-service session.

Current scenery is a mixture of mapped geometry, measured terrain and imagery derivatives. It must not be described as uniform photogrammetry or exact MS Flight Simulator fidelity. Source gaps, age, resampling, shoreline detail and regional datum handling remain acceptance concerns. Decorative beach rocks/pebbles are intentionally disabled.

### Water, terrain color and weather

Water appearance uses filtered sky/scene-sun reflection and wind-driven ripples; dynamic object reflection is not claimed. The water clock normally freezes while paused. Terrain coloring preserves source imagery and classified vegetation treatment rather than applying a global green tint. Snow placement uses terrain/latitude/slope logic where available.

Weather has two paths: physics settings are written into solver commands, while `UFlightlineWeather` controls visible cloud/fog/precipitation and wetness sinks. A visual rain effect alone is not evidence of every wet-runway, icing, snow-depth or aerodynamic effect.

## 8. Navigation and airport guidance

`UFlightlineRouteGuides` uses WGS84 geodesic helpers for destinations and range. The new-game destination is Mount Washington, NH. N cycles JFK/KJFK, then Montreal/CYUL; H controls visibility. `BuildRoute()` retains a historical default destination for existing Montreal tests, while runtime selection is explicit.

All routes have 5,000 ft MSL gate centers, a maximum spacing of 2 NM, a 600 m × 240 m gate aperture, and up to 12 preview gates / 48 instanced beam segments. Navigation updates at 4 Hz; text is rebuilt only when its formatted value changes. Desktop text sits below the map; world text identifies the active gate.

Distance to destination is horizontal geodesic ground range in NM. Distance to the next gate is a separate horizontal range. Neither is slant range. Fixed-altitude cruise gates are not departure/arrival procedures or terrain avoidance; Mount Washington's summit is above 5,000 feet.

Airport locator visibility is a game aid distinct from physical runway light photometry and real-world visibility. Do not infer that every source-listed facility has a fully modeled, surveyed runway or certified approach lighting.

## 9. Dogfight and ballistics

```mermaid
flowchart LR
    Start[Prepare nearby guns-only encounter] --> Enemy[Enemy F-16-inspired actor and duel state]
    Enemy --> AI[Game steering / turn / speed logic]
    AI --> Track[Relative position and track velocity]
    Track --> Radar[Radar detection, scope scale and lock]
    Radar --> Cue[Canopy diamond and lead cue]
    Trigger[Allowed trigger edge / held-fire state] --> Muzzle[Muzzle position plus inherited player velocity]
    Muzzle --> Round[Substepped gravity and wind-relative drag]
    Round --> Hit[Swept intersection with moving target]
    Hit --> Health[Health / ammo / encounter outcome]
    Round --> Tracer[Depth-tested world tracer segment]
    Health --> Enemy
```

`FFlightlineDuel::EPhase` contains `Off`, `Waiting`, `Engaged`, `Won` and `Lost`. `UFlightlineDogfight` owns the opponent actor and encounter model. The enemy uses game steering/speed logic with a terrain floor; it is **not** a second JSBSim flight model and therefore does not share the player's full aerodynamic fidelity.

Gun rounds begin ahead of the aircraft at the modeled muzzle, inherit player world velocity, and use a muzzle speed of 1,030 m/s. `AdvanceRound` applies gravity and quadratic drag relative to the wind, scaled by density. Encounter updates cap their input step and substep rounds toward 120 Hz. Swept hit tests account for target movement rather than relying only on endpoint overlap. Lead prediction uses the same approximate round integration and tracked target motion.

Radar scope scale adapts to contact range; contact detection, track/lock state, outside-canopy cues and firing permission are related but separate concerns. This is an original game radar/ballistics model, not a validated F-16 fire-control reconstruction.

## 10. VR lifecycle and performance design

```mermaid
flowchart TD
    Desktop[Desktop mode] -->|VR launch / F10| Request[Request OpenXR / enable HMD]
    Request --> Active{Stereo session active?}
    Active -->|No| Fallback[Paused desktop-safe fallback / status]
    Active -->|Yes| Conditions{Tracked, focused and worn?}
    Conditions -->|No| Wait[Paused; neutral controls; explicit resume]
    Wait --> Conditions
    Conditions -->|Yes| Ready[HMD camera ready; seated origin / recenter]
    Ready --> Menu[VR menu / paused]
    Menu -->|P or joystick resume| Flight[VR flight]
    Flight -->|tracking / focus lost| Wait
    Flight -->|menu| Menu
    Flight -->|F10 / desktop selection| Restore[Disable HMD and restore tagged quality overrides]
    Restore --> Desktop
```

`FFlightlineVRState` separates requested, stereo-active and ready. Ready requires tracking, focus and a worn-state check. Loss of readiness pauses and neutralizes controls. `TickVR` owns the safety gate, head pose observations, timing collection, menu updates and view recenter behavior. Recenter changes the view/origin, not the aircraft world pose.

VR quality values are applied with a tagged temporary console-variable priority and restored on leaving VR. Performance, Balanced anti-flicker and Sharper/GPU-heavy tiers remain distinct. In the playable binary the Performance scales are 65/80; the unpromoted source candidate uses 55/75. Balanced remains 75/85, and Sharper 100/100. Primary and XR secondary percentages are separate settings, not a direct headset panel resolution specification.

The policy disables expensive reflection/ray-tracing features in VR, retains temporal anti-aliasing treatment, and leaves headset pacing to the XR path rather than imposing the desktop software frame cap. Enabling desktop VSync alone is not a fix for headset reprojection artifacts.

### Current performance evidence and limits

| Observation | Result | Interpretation |
|---|---|---|
| Worn baseline flight | 2,311 tracked frames; wall median 27.62 ms; GPU median 15.10 ms / p95 19.46 ms | About 36 app FPS; insufficient GPU headroom for native 72 Hz |
| Temporary lower-resolution, focused but paused | 3,491 focused samples; wall median 13.93 ms; GPU p95 11.10 ms | About 72 app FPS in that paused view; not moving-flight acceptance |
| Compiled candidate automated flight | Wall p95 182.25 ms, max 900.02 ms | Rejected; severe stalls remain |
| Subsequent normal candidate flight | No usable focused timing samples | Rejected as a performance comparison after focus loss |

Application wall times and RHI counters are not compositor delivery, USB transport latency, ASW state or motion-to-photon measurements. Game-thread counters can include XR pacing waits. “Tearing” remains a wearer-observed symptom; it has not been isolated to a single display/compositor cause or certified fixed.

## 11. Persistence, files and packaging

```text
WindowsBuild-VR-Candidate/
├── Flightline.exe                     launcher
├── *-RELEASE.json                     build/data identities and limitations
└── Flightline/
    ├── Binaries/Win64/Flightline.exe   actual packaged game executable
    ├── Content/Paks/                  cooked Unreal assets/containers
    ├── FdmRuntime/                    portable Python, bridge, JSBSim and models
    ├── SceneryRuntime/                local regional/terrain/city/scenery data
    └── Saved/
        ├── Controls/                  explicit joystick calibration
        ├── Flightline/session-v1.json  mission/view/weather preferences
        ├── Config/Windows/            engine user preferences
        └── Validation/                diagnostic outputs
```

Session preferences are not a saved solver state or replay. Calibration, engine settings and session preferences must be protected independently during tests and promotion. A code-only update must not silently replace cooked assets, terrain derivatives or shoreline masks. Source, staged builds, promoted builds and rollback packages have separate identities.

## 12. Validation and release flow

```mermaid
flowchart LR
    Spec[Small requirement / defect work unit] --> Change[Source, data or asset change]
    Change --> Build[Compile Editor and Game; cook if assets changed]
    Build --> Native[Native math, controls, VR and gameplay regressions]
    Native --> Stage[Stage exact executable + matched assets/data]
    Stage --> Probe[Actual input, solver, visual and moving-play checks]
    Probe --> VR[Worn tracked VR / focus / readability checks when affected]
    VR --> Decision{Acceptance evidence sufficient?}
    Decision -->|No| Preserve[Preserve failure and fix / investigate]
    Preserve --> Change
    Decision -->|Yes| Backup[Verify hashes and create rollback]
    Backup --> Promote[Promote exact tested package]
    Promote --> Smoke[Published package smoke test]
    Smoke --> Status[Update release evidence and status]
```

The current native suite has 45 tests. It covers focused areas including input mapping/ownership, VR safety/profile restoration, cockpit/control behavior, dogfight geometry/ballistics, geodesy, route guides, terrain/coasts and airports. Native tests do not prove physical joystick travel, cockpit realism from every angle, a full regional route matrix or VR comfort.

The feature-parity ledger still has 175 parent requirements: 60 partial, 115 open and zero fully checked. The specification set includes 31 system requirements, 10 interface contracts and 27 verification procedures. These counts describe document/acceptance state; they are not a claim that every missing subsystem was implemented.

Acceptance should preserve rejected runs instead of replacing them with a favorable rerun. Compare the same scene, route, weather, input mode, quality settings, power state and warmup. Qualify normal user input separately from a guarded automation pilot. A connected headset or nonzero stereo frame counter is insufficient: performance tests need continuous valid focus and unpaused-flight samples.

## 13. Design debt and recommended next architecture

This section is a **proposal**, not a description of additional implemented classes.

| Current issue | Proposed improvement | Proof required |
|---|---|---|
| Pawn coordinates many unrelated responsibilities | Extract solver transport/health, input routing, scenario lifecycle and view/VR into focused services/components | Same controls, reset/fault behavior and session regressions; no second physics authority |
| Scalar JSON fields and compatibility units | Versioned typed control/state envelopes with explicit units, frame, timestamp and sequence | Backward-compatible reset/telemetry tests and stale/out-of-order rejection |
| Per-component rather than global streaming allowance | Shared frame-aware commit scheduler with upload/mesh/retirement budgets | Moving desktop and worn-VR tail latency; source coverage and visual continuity retained |
| Large streamed resource operations | Smaller immutable chunks, staged uploads, cancellation/generation IDs and measured commit costs | No holes on replacement; bounded worst-frame observations, not only averages |
| Mixed instruments, geometry and display rendering | Separate instrument bindings/system validity from cockpit mesh/texture authoring | Power/failure-state tests and readable stereo instruments |
| VR test modes can interfere with captures | One explicit scenario/recorder with screenshot ownership and flight-only timing windows | Fresh artifacts, known duration/distance, focus history and reproducible results |
| App counters do not prove headset delivery | Correlate app timing with actual compositor/runtime diagnostics and wearer reports | Native cadence / reprojection / USB qualification and longer comfort soak |
| Reference scope exceeds current implementation | Continue small source-backed specification slices instead of claiming complete FlightGear parity | Requirement-level evidence tied to exact binary/data revisions |

### Proposed ownership diagram

```mermaid
flowchart LR
    Root[Aircraft actor / composition root] --> Input[Input router]
    Root --> Dynamics[Solver transport and health]
    Root --> View[View / VR controller]
    Root --> Systems[Aircraft systems and instrument bindings]
    Root --> Scenario[Scenario lifecycle]
    Stream[Shared scenery commit scheduler] --> Terrain[Terrain / cities / roads / vegetation]
    Dynamics -->|typed immutable state| Systems
    Input -->|typed command| Dynamics
    Dynamics -->|typed state| Root
    Scenario --> Dynamics
```

## 14. Source map and evidence

Paths below are relative to the project root. Method names identify the implementation entry points; this document does not require importing FlightGear code or assets.

| Design topic | Source / evidence |
|---|---|
| Composition and frame loop | `Source/Flightline/FlightlinePawn.h`, `FlightlinePawn.cpp` (`StartDynamics`, `ApplyTelemetry`, `Tick`, `EndPlay`) |
| Game classes | `Source/Flightline/FlightlineGameMode.*`, `FlightlineDogfight.h` |
| Joystick and input arbitration | `Source/Flightline/FlightlineJoystick.*`, `FlightlinePawnJoystick.cpp`, `Tests/FlightlineJoystickControlAutomation.cpp` |
| Backend, units and scheduling | `WindowsBuild-VR-Candidate/Flightline/FdmRuntime/backend.py`, `geography.py`, aircraft model XML |
| VR lifecycle/profile | `Source/Flightline/FlightlineVR.*`, `Tests/FlightlineVRAutomation.cpp`, `Tools/validate_vr.ps1` |
| Cockpit | `Source/Flightline/FlightlineCockpit.*`, fighter cockpit implementation files and `FlightlineEnemyF16.*` |
| Combat | `Source/Flightline/FlightlineDogfight.*`, `Tests/FlightlineDogfightAutomation.cpp` |
| Regional world | `Source/Flightline/FlightlineRegionalTerrain.*`, `FlightlineCityScenery.*`, `FlightlineDensityBudget.h` |
| Roads / traffic / vegetation / airports | Matching `Source/Flightline/Flightline*.h/.cpp` components |
| Water / weather / audio | `FlightlineWaterAppearance.*`, `FlightlineWeather.*`, `FlightlineAircraftAudio.*` |
| Navigation | `FlightlineRouteGuides.*`, `FlightlineGeodesy.h`, `FlightlineGlobalGeodesy.h`, `FlightlineMiniMap.*` |
| Preferences | `FlightlineSessionSettings.*`, pawn session implementation |
| Scenery authoring | `Tools/scenery.py`, `Tools/Scenery/SKILL.md`, `SceneryProfiles/northeast-great-lakes.json` |
| Accepted 5,000-ft package | `Saved/Validation/GuideAltitude5000-20261219/release.json` |
| VR baseline and temporary comparison | `Saved/Validation/VRFrameRate-20261219/` |
| Unpromoted VR candidate | `Saved/Validation/VRPerformanceTune-20261219/readiness.json` |
| Requirement/specification state | `Docs/FlightGear-Parity/STATUS.json`, `Specifications/INDEX.md`, `ARCHITECTURE.md` |

The accompanying HTML edition renders the diagrams without a network connection. The Markdown retains editable Mermaid diagrams. The source inventory records the inspected file hashes so later readers can distinguish this snapshot from subsequent code changes.


## Optional compact cloud scenery extension

The separate `WindowsBuild-Cloud` client retains accepted graphics behavior and adds an explicit cloud-scene readiness bridge. `FlightlineCloudScenery.h/.inl` exposes in-memory availability checks, bounded requests and read leases to terrain, buildings, roads, traffic, vegetation, elevation and the minimap. An immutable local source-image catalog distinguishes source existence from current cache availability, preserving original photo/map selection after a cold start. A dedicated Unreal worker exchanges atomic local JSON snapshots with the separate Python cache controller. HTTP, SHA-256 verification, extraction and eviction run outside the game/render threads and outside JSBSim. Pending preparation jobs hold leases before entering the worker queue. Eviction first withdraws availability, waits for a consumed-generation acknowledgement, then rechecks leases before deleting files.

The Python launcher keeps the game at normal priority while its own cache work runs below normal. It admits one bandwidth-limited transaction at a time, reserving compressed and expanded storage. Terrain resource phases and terrain/city scene commits are staggered; these are work-count limits, not a hard wall-time guarantee. Existing driver, geometry-registration, VR compositor or solver stalls are separate risks.

The full compact installation budget is 5,000,000,000 logical bytes including core, metadata, cache, partial/extraction workspace and normal settings/log growth. The service is application accounting rather than an OS quota. The original full offline package is untouched; keeping it, the hosting objects and developer files on this PC still consumes their separate storage. Production downloads default disabled with a blank HTTPS origin. Cached offline mode runs the controller without network transfers; cloud mode requires explicit configuration. Hosting objects have been prepared, not published.

See [Cloud specification and operating guide](Specifications/CLOUD-SCENERY.md) and `Saved/Validation/CloudScenery-20261219` for build-specific evidence. Physical worn-headset qualification must remain distinct from automated desktop transfer/performance tests.
