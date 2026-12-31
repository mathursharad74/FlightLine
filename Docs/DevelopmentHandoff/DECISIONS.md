# Decisions, history and lessons

This is a reconstructed history of meaningful user choices and implementation decisions. Individual transition dates are not invented; inspect historical files for their recorded dates. Current source and latest evidence supersede early notes.

| Stage / decision | Reason and consequence |
| --- | --- |
| Simple FlightGear-inspired browser prototype | Fast initial keyboard-controlled game. Earlier Three.js/JS graphics were already GPU rendered; code language alone was not the main realism limitation. |
| Windows executable and launcher validation | User required local desktop execution and encountered verification/launch problems. Current deliverable is a complete Unreal package, not just a lone copied EXE. Windows trust/signing was not established as solved for every distribution machine. |
| Correct reversed left/right controls and add validator | Input signs/frame conventions became explicit contracts. Maintain meaningful integration tests rather than relying on perceived camera movement. |
| Boston/Logan aerial/building scenery | User requested map-based 3D objects, then photorealistic materials/light and corrected density. Geographic correctness precedes decorative detail. |
| Native Godot/Vulkan intermediate build | A playable native renderer while Unreal/toolchain were unavailable; GDScript control logic with C++ renderer. Historical controls/FPS do not describe current Unreal. |
| Stock 170B, 145 hp selected by user | Research/manual/FAA targets and JSBSim calibration. C172 proxy derivatives remain acknowledged. Downloading all FlightGear was unnecessary to use JSBSim; no located stock 170 model established exact handling. |
| Mouse and keyboard free look selected | Head pose is independent from authoritative aircraft dynamics. Camera movement must never become aircraft steering. |
| Unreal migration explicitly approved | Chosen foundation for C++ gameplay/D3D12/Lumen/Nanite and mature assets; writing a new raw OpenGL engine would consume effort without supplying detailed content or correct aerodynamics. Unreal installation/sign-in were user prerequisites and are now complete. |
| SM6 and rendering configuration | Editor warned VSM required SM6. Current Windows uses D3D12 + SM6; preserve explicit shader/RHI settings, then confirm runtime adapter. |
| Loopback-only offline runtime | User questioned firewall/network prompts. FDM IPC is 127.0.0.1 only; no internet/LAN service gameplay requirement or firewall opening. Build-time tooling can use local services distinct from game dependencies. |
| Classic 172 cockpit selected | Later reference-driven visual target; no simultaneous authorization to replace 170B physics. Mixed configuration must be stated clearly. |
| Free cursor, visible Exit, Q/A zoom | Direct user requests after losing mouse access and finding view too close. Z/X rudder avoids conflict with A zoom. Esc frees/pauses. |
| References expanded to user screenshots and real cabin video frames | Primary full-panel screenshot defines layout. Real side image informs molded vent/pillar; 172RG image informs physical detail only. UI/tooltips/checklist are not commands or textures. |
| Smooth geometry/4K live atlas | Address angular silhouettes, cabin gaps, odd gauges and artifacts. Retain GPU measurements; increasing texture resolution alone cannot repair topology/proportion. |
| Shared layout/material regression | CPU atlas transformations and physical bezels share coordinates. New lip lacked a cached material and rendered the default checkerboard; an explicit fallback and automated material check prevent a repeat. |

## Failures and corrections to preserve

1. **Wrong winding/dark procedural shapes.** Clockwise Unreal indices and authored normal consistency fixed backface shading. The test uses Epic's generated cube as an independent winding fixture; do not redefine the test to fit wrong source.
2. **Caps/seams with distorted normal maps.** Separate cap rims, welded side closure normals, orthogonal tangents and perimeter edge UVs fixed shading/texture stretching. Flat cap normals must not be welded into bevels.
3. **Scaled/rotated primitive distortion.** Parent nonuniform scale altered cylinder shape/endpoints. Build tubes in mount coordinates or use a deliberate transform decomposition.
4. **Atlas registration failure.** Naive world-width scaling and Canvas transform batching misaligned gauge centers. Current plane scale and CPU mapped coordinates were verified in rendered screenshots.
5. **Near-coplanar glare lip/deck.** A full ellipse sat ~.005 cm below deck at crown, risking depth artifacts. Front half-ellipse and deck now share one boundary; render quality is not established by nondegenerate triangles alone.
6. **Checkerboard despite passing mesh topology checks.** Missing cached vinyl material produced fallback. Material ownership/loading is now tested, proving why actual packaged render checks are necessary.
7. **Invisible standalone label text.** Transparent atlas masking hid lower legends; backed placards supply alpha. Avoid covering live gauge disks with later-drawn labels.
8. **Overlapping RPM/breaker area.** RPM moved to shared 1020,710 position; verify radius and component extents when changing density.
9. **Opaque windshield shoulder fins.** Removed unrealistic upper portions intersecting window view; preserve intentional glass apertures.
10. **Roof too dark or flashing-looking glass.** Correct geometry normals plus approximate bounce lighting made roof readable; restrained window Fresnel avoids strong patchy reflections. Replacing lights/glass requires daylight/shadow/motion checks.
11. **Unreal self-container Add assertion.** Reallocating an array while adding a reference to its own element asserted. Copy values before Add.
12. **Coverage test selecting wrong attachment.** Fixed mount identified by name FixedCockpitMount, not the last parent/yoke; otherwise rays validate the wrong frame.
13. **Automation output in wrong folder or stale reports.** Use absolute ReportExportPath, check timestamps/test identities and actual exit status.
14. **Native UI test interrupted desktop activity.** Do not claim actual Exit clicking passed merely because state logic passed. Keep current UI evidence separate and avoid repeatedly taking focus during unrelated user activity.

## Choices still open

- Coherent aircraft configuration: remain with 170B physics / 172-inspired visuals or deliberately migrate all physics/systems/visuals to a specified 172 variant.
- Replace procedural cockpit with a licensed, dimensioned authored asset or improve original meshes. Asset cost/rights and fit are separate from choosing a stronger AI model.
- Airframe-specific dynamics data acquisition. NASA airfoil drag research helps assumptions, not full 170B handling validation.
- Avionics/electrical depth, flight-control hardware and head tracking.
- Local terrain/airport modeling versus licensed online photogrammetry. Online sources change the current offline product contract.
- Quantitative visual quality, sustained-performance and realism release criteria. MSFS parity cannot be accepted through a single screenshot or FPS number.

The next model may improve engineering/artwork while keeping these contracts. It should propose justified changes with evidence, not preserve every historical implementation detail as an eternal constraint.

