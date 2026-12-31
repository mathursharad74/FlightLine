# Water, downtown performance and building palette - 15 December 2026

User reports headache-producing water flicker and downtown stutter; requests colored buildings and asks whether DLSS5 is active. Keep headset play closed during investigation. Preserve joystick calibration,1.5x command gain, solver-driven surfaces, P/Space and the optimized VR profile.

## Water
Baseline includes opaque flat legacy aerial photos across harbor water while the measured land mesh has water holes and an ocean plane underneath. Existing aerial retirement incorrectly requires land elevation on water. Add a visual-coverage query distinguishing known mapped water from missing land elevation; physics height queries remain unchanged. Retain fallback imagery on unknown land. Replace noisy reflective ocean shading with a bounded, broad-gradient stable material and inspect coast seams and water from stationary/moving views.

## Downtown performance
Run the same60-second actual trimmed flight through Boston before/after, recording CPU/GPU frame percentiles, memory, hitches and source handover timings. Move immutable traffic spawn preparation and old buffer destruction off the game thread. Profile actual handovers; no desktop result certifies VR cadence. Keep source-aware scenery and moving traffic.

## Building colors
Refresh shared brick, stone, glass and roof graphs with distinct muted Boston-inspired colors; keep mesh geometry and draw-call batching. These are material-class approximations, not survey-verified individual building colors. Filter existing original procedural facade textures without sharp mip filtering.

## Upscaler verification
Project plugins/config/source show TSR (AA method4); no NVIDIA DLSS plugin. NVIDIA's official https://developer.nvidia.com/rtx/dlss page lists DLSS4.5 plugin for UE5.8 (October2026 package). DLSS5 integration is not present. Do not claim that changing upscalers or generated frames fixes CPU/transport stalls. User asked about current usage, not to install an unofficial plugin.

## Acceptance
Native fixtures for water coverage and worker-spawn validity; compiled/cooked package; rendered palette/coast/water inspection; moving-flight baseline comparison; joystick/combat regressions if affected. Record remaining physical headset/driver limits honestly. No automatic VR launch while headache-causing flicker remains unreviewed by wearer.

## Results
24 native tests pass with no test warnings; compiled/cooked package and final code restage succeed. Images inspected: harbor overlays gone, colored brick/stone/glass and slate roofs visible. Runtime reflection log pairs all61 Aerial actor meshes with hidden=True. Shared water shader is unlit/opaque. Physics NoData/unknown land remains unchanged. Traffic handover max1.7598->.9295ms in matched60s flights; vehicle spawn prep and old arrays now on worker.
Desktop wallmedian13.713->17.078ms, GPUp9513.212->16.543ms; power/clock changed from59.36W/2139MHz to40.23W/1586MHz, so no controlled GPU FPS improvement claim. PowerOnline=True; current enforced NVIDIA limit40W; no power/driver settings changed.
VR now defaults to existing Performance65/80, with optional tier CLI for reproducible profiling and r.RayTracing.Enable=0 scoped to VR. Native tests check presets and restoration. Attempted headset-rendering benchmark had stereo_active=False, so it is not VR performance evidence. Forced-noheadset fallback passes (freshmanifest exit0); corrected validation script success exit status after a wrapper falsely treated null LASTEXITCODE as failure. No headset was requested while user reported headache. No automatic relaunch.
Full evidence and package hash: Saved/Validation/WaterCity-20261215/release.json. Keep physical acceptance and GPU-power/driver diagnosis open.
