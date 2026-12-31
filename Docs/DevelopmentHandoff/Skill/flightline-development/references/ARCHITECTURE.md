# Architecture and implementation design

## Runtime boundaries

```mermaid
flowchart LR
  Input[Keyboard / Slate buttons] --> Pawn[Unreal FlightlinePawn]
  Pawn -->|JSON controls/reset/pause| Bridge[Loopback UDP / backend.py]
  Bridge --> Solver[Compiled JSBSim C++ / aircraft XML]
  Solver --> Bridge
  Bridge -->|JSON telemetry / reset acknowledgement| Pawn
  Pawn --> Cockpit[Live gauges / yoke animation]
  Look[Mouse / keyboard head movement] --> Head[Independent head mount / camera]
  Pawn --> Aircraft[Aircraft world transform]
  Aircraft --> Head
  Aircraft --> Cockpit
  Assets[Local geography / PBR assets] --> Scene[Logan map / scenery]
  Scene --> GPU[Unreal D3D12 renderer]
  Head --> GPU
  Cockpit --> GPU
```

The aerodynamic state belongs to JSBSim. The Pawn applies authoritative telemetry to the aircraft transform, sends controls, handles readiness/reset/pause and owns camera/UI behavior. The camera is a child transform; looking does not feed back into forces or aircraft rotation. The renderer supplies scenery, cockpit meshes, lighting, materials and visibility. Editor Python scripts prepare assets; they are not a gameplay graphics engine.

## Source responsibilities

| File / folder, relative to project | Responsibility |
| --- | --- |
| Source/Flightline/FlightlinePawn.cpp/.h | Child solver launch, loopback transport, telemetry conversion, lifecycle, keyboard/mouse/Slate UI, aircraft and head transforms |
| Source/Flightline/FlightlineGameMode.cpp/.h | Runtime/game-mode setup; inspect actual map and bootstrap behavior before scene changes |
| Source/Flightline/FlightlineCockpit.cpp/.h | Gauge calibration, telemetry cache, timed atlas redraw and animated yokes |
| Source/Flightline/FlightlineCockpitGeometry.cpp | Fixed cabin shell, rounded procedural meshes, bezels, radio/control geometry, material assignment and cabin lights |
| Source/Flightline/FlightlineCockpitDrawing.cpp | Original live face artwork and placards drawn into atlas |
| Source/Flightline/CockpitLayout.h | Shared nominal atlas coordinates/radii for drawing and physical bezels |
| Source/Flightline/FlightlineValidationDriver.cpp/.h | Packaged render fixtures, motion capture, paused stability and route timing |
| Source/Flightline/Tests | Engine automation for gauges, coverage, mesh integrity and Pawn/FDM/view behavior |
| Source/Flightline/Flightline.Build.cs | Native module dependencies and NonUFS runtime staging |
| FdmRuntime/backend.py | Portable host, 120 Hz scheduling, reset/telemetry/control protocol, idle/shutdown |
| FdmRuntime/models and prepare-model.py | Editable aircraft/engine/system XML and derivative-model preparation |
| FdmRuntime/validate_fdm.py, validate_transport.py | Actual solver and child-process transport checks |
| Tools/import_assets.py, build_scene.py | Unreal asset import, materials and Logan scene generation |
| Tools/correct_building_source.py | Source classification/unit/duplicate/hole correction |
| Tools/generate_scene_geometry.py, validate_scene_geometry.py | Hole-aware generated geometry and validation |
| Tools/create_c172_materials.py, tune_window_glass.py | Classic cockpit material creation and restrained window-glass tuning |
| SourceAssets | Staged raw inputs, manifests and development references |
| Content/Flightline | Cookable Unreal map, meshes, materials and textures |
| Build-Unreal.ps1 | Editor compile, optional import and Windows BuildCookRun packaging |

## Solver and transport contract

The bridge uses JSON datagrams on 127.0.0.1 only. Unreal binds its client locally and chooses the backend port as 49000 + processID modulo 10000; 49017 is the documented standalone backend example, not the game-wide fixed port. The Pawn validates incoming telemetry sender address/port, reset identity, required finite fields and backend error state. The backend accepts commands from loopback senders; it does not authenticate senders or apply command validation equivalent to the Pawn telemetry checks. Missing/stale/error telemetry freezes flight; the current Pawn marks the solver unready after more than 3 seconds without accepted telemetry. Inspect current timeout constants in Pawn.cpp before changing them.

Typical reset payload:

```json
{"action":"reset","reset_id":3,"mode":"airborne","x":0,"y":600,"z":0,"heading":40,"ias":95,"paused":true}
```

- Reset position is east/up/south metres, heading clockwise degrees from north, IAS knots. Airborne uses a trimmed initial condition; runway uses taildragger contacts.
- Retries retain the same reset_id; duplicate IDs are idempotent. Telemetry last_reset_id acknowledges completion.
- Adopt returned trim and throttle before sending subsequent controls. Otherwise reset immediately fights its own trimmed condition.
- Elevator positive pulls up, aileron positive banks right, rudder positive yaws right, range -1..1. Throttle/flap/brake range 0..1; flap 1 = 40 degrees. More negative trim means nose-up in this JSBSim convention.
- Pause halts integration while heartbeat/telemetry continues. Exit sends shutdown and closes resources; idle timeout handles orphan cleanup after 20 seconds without traffic.
- Solver integration 120 Hz is distinct from Unreal display FPS and gauge refresh. The Pawn drains queued telemetry and sends latest controls at a maximum of 120 sends/sec. Transport scheduling should not be inferred from the renderer's median FPS.

The older bridge README calls the client Godot because the bridge originated there. The wire convention remains compatible; Unreal performs explicit conversion. A future direct C++ JSBSim integration is possible, but it is not required to use a compiled aerodynamic solver today and would need lifecycle/reset/error/performance equivalence tests.

## Frames and units

| Quantity | Bridge | Unreal / cockpit |
| --- | --- | --- |
| Position | x east, y up, z south; metres | X=-z*100 north, Y=x*100 east, Z=y*100 up; cm |
| Pitch | radians, positive nose-up | degrees, positive pitch |
| Yaw | radians, negative clockwise heading | Yaw=-yaw converted degrees |
| Roll | radians, negative right bank | Roll=-roll converted degrees; positive lowers right wing |
| IAS/TAS | knots | Airspeed display MPH: knots*1.150779 |
| Altitude | up metres, also other telemetry | feet from y*3.28084 |
| Vertical speed | metres/sec | ft/min conversion |
| Fuel | pounds/gallons | total US gallons, not usable reserve |
| Heading | solver heading | true degrees; no magnetic-variation model |

Linear trajectory comes from solver NED velocity, not camera direction. Global/world-origin management must be designed before extending beyond the current Boston area. No native render interpolation guarantee is asserted here; inspect Pawn.cpp and measure high-rate flight when designing smoothing rather than altering authoritative physics.

## Cockpit construction

The fixed cockpit mount is a child of the aircraft root. Current pilot origin is (-10,-23,75) cm, plus mount offset (0,5.75,0) and scale (1,.75,.75). Fixed cabin local bounds are roughly X[-158,105], Y[-49,96], Z[-130,57]. These photograph-driven dimensions are implementation choices, not measured factory dimensions.

The closed floor, firewall, sidewalls, curved headliner and rear bulkhead establish coverage. Window apertures are intentional. A smooth 48-step roof/crown avoids faceted strip shading. Forward windshield shoulder is limited to X83..105, Z-41..-8 rather than an opaque fin through the glass. A rounded A-pillar/window joint completes the boundary.

The current panel top is a shallow arch, center Z-9 and edges near Z-23, rather than a rectangular slab. A padded front half-ellipse with 96 steps meets a Hermite deck with 24 depth steps at a common seam; deck runs to X105, Z-8. Analytic ellipse normals and matched boundary normals avoid depth fighting and abrupt highlights. Assign vinyl explicitly to both sections: an empty material cache previously produced Unreal's checkerboard fallback.

Procedural rounded cushions use bevel rings with duplicated closure vertices, separate flat-cap rims, welded side seam normals, perimeter/height edge UVs and orthogonal tangent bases. Tubes use 32 radial sections and are generated directly in mount space. Rotating/scaling an engine cylinder beneath a nonuniform parent previously distorted its endpoints. Bake relevant rotations into procedural positions/normals/tangents instead.

Unreal front faces use clockwise winding. The builders author conventional normals, then swap triangle indices 2/3 once before upload, leaving authored normals unchanged. The mesh test independently checks this against Epic GenerateBoxMesh. Reversing normals while flipping indices recreates a prior dark/backface failure.

Avoid adding a container's own element by reference during a potentially reallocating Add; copy the FVector value first. Keep seam/flat cap vertices separate where their normals or UVs differ. Two-sided rendering is not a remedy for wrong winding or a hole in an opaque cabin.

Yoke hubs are UStaticMeshComponent entries; their child geometry attaches with KeepWorldTransform. Tick animates aileron rotation and elevator translation. Preserve that attachment/animation contract when replacing the yokes with authored meshes. Appearance may be changed without changing control signs.

## Live atlas and registration

Face atlas: 4096×2048; nominal drawing coordinates: 2048×1024. Canvas wrappers scale points, strokes, fonts and polygon vertices on CPU. Each gauge applies center-preserving scale 4/3; physical bezels use nominal radius*4/3. Do not double-scale or return to CanvasPushRelativeTransform: batched transform behavior previously misregistered faces.

Nominal coordinates currently in CockpitLayout.h:

| Instrument | U,V |
| --- | --- |
| Airspeed / attitude / altitude |450,330 /640,330 /830,330 |
| Turn / heading / VSI |450,530 /640,530 /830,530 |
| NAV upper/lower |1020,330 /1020,530 |
| Fuel / flaps / trim / electrical |160,430 /310,430 /160,590 /310,590 |
| RPM / elapsed timer |1020,710 /240,290 |
| Radio region |U 1160..1490, V 260..650 |

Main nominal radius 62, engine 46, clock 40. Physical pixel mapping is:

```cpp
FVector(69.48f, 23+(U/2048.f-.5f)*132, -31+(.5f-V/1024.f)*66)
```

Atlas plane location (69.85,23,-31), rotation (0,90,90), scale (.99,.66,1). The .99 width compensates composition under the rotated/nonuniform mount. Changing it to 1.32 broke registration despite apparently matching the nominal coordinate width. When changing dimensions, derive both mappings and verify in rendered close-up, not arithmetic alone.

The telemetry Values structure stores MPH, altitude in ft, VSI, RPM, total fuel in gal, flap degrees, trim, pitch, roll and true heading. SimTime drives elapsed clock. Dirty faces redraw at 20 Hz rather than rebuilding on every frame; stationary fixtures can reuse the atlas. The face material is masked/unlit with eye-adaptation compensation; it supplies disks/screens/placards while the physical panel stays lit. Standalone Canvas text did not reliably retain the alpha mask; backed placards made lower switch labels visible. Placing a placard after a gauge can overpaint it, so inspect draw order and shared bounds.

## Materials and lighting

Original 2K CC0 fabric_leather_02 and dirty_carpet scans provide diffuse/normal/roughness; finer scaled/blended normals serve panel/headliner. Normal imports are linear normal compression with green-channel inversion for the retained OpenGL source; roughness is linear. Verify orientation before changing tangent/import conventions.

Current cabin lights approximate indirect bounce where moving procedural meshes do not provide the same GI as authored static assets: WindowBounce rect 7000 lumens at (10,23,20), pitch -42, radius 230, casts shadows; CabinBounce 4000 at (-35,23,25), downwards, radius 200, no shadows; RoofBounce 2500 at (-25,23,0), upward, radius 250, no shadows. These are art-driven settings, not physically measured cockpit illumination. Replacing them requires checking roof/footwell readability and exterior light consistency.

Window glass is intentionally restrained: tint (.8,.9,1), roughness .12, specular .1, opacity .002 + .025 × Fresnel, two-sided translucent. Earlier strong reflections caused patchy visual artifacts. Gauge lenses use different settings; do not apply window fixes blindly to instrument glass. Screen resolution, exposure, TSR and shadow history influence visible temporal changes.

## Scenery and asset pipeline

Staged inputs include MassGIS 2023 imagery, municipal building outlines/heights, runway geography and Poly Haven PBR/HDR. Stage-Assets.ps1/stage_assets.py validate/copy raw inputs and hashes. import_assets.py imports and configures textures and preserves an existing Logan map. build_scene.py creates cookable scene assets. correct_building_source.py → generate_scene_geometry.py preserve courtyards and produce native geometry; read their validation reports before rerunning.

The correction summary records 16,098 raw features → 15,832 output polygons / 333 holes, with 139 MOBILE, 4 FOUNDATION, 10 RUIN, 104 OVHD-WALKWAY, 9 CONSTRUCT exclusions; zero exact rounded duplicate polygons removed. Heights use US survey foot conversion. This did not prove current Logan building correctness or reconcile source dates. Terrain remains largely a flat aerial layer; photographs include baked shadows/roof imagery. Repeated facades and generic props are still the largest realism limitation.

Content is local and cookable; raw source/reference material is development input. Manual scans and user screenshots are not runtime textures. Preserve manifests/attribution with packaging. Credentials/private config are not part of a shareable handoff; do not copy full DefaultEngine.ini or build metadata that can contain secrets merely to document renderer settings.


