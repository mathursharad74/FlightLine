# Verified Windows environment build — 26 October 2026

WindowsBuild/Flightline.exe is the current successfully packaged Development build (Saved/environment-final-package.log). All14 engine tests passed; one warning is Unreal Editor home-screen HTTP connectivity timeout, traced to Editor/MainFrame/HomeScreen, not a game weather/network dependency. The expanded Pawn regression checks menu pause/free-cursor and recapture guards. Material import completed with zero errors and two API deprecation warnings.

Five actual packaged D3D12 1920x1080 fixtures exited0: weather, menu, forest, moving traffic and cloud comparison. Their logs Saved/final-*-runtime.log contain no shader compilation failures, fatal errors or vegetation UV streaming ensure. Inspected captures show windshield rain/exterior streaks, sparse falling snow, visible volumetric clouds, readable weather menu, actual source-masked trees/shrubs and vehicles on mapped road ribbons. Menu JSON confirms pause, released cursor, visible controller cursor and resume/recapture guards. Physical touchpad/keyboard event delivery still needs user review; these tests invoke actual handlers.

Traffic showed150 simulated/134 visible cars, about40,770m aggregate actual arc travel in30s. Road widths are approximate and junction simulation is absent. Forest fixture showed104 trees/45 shrubs/47 grass instances, without moving the aircraft; this establishes rendering, not photorealistic forest quality. Statewide coarse aerial imagery is visibly blurred near ground; foliage and building assets remain a prototype.

RTX5060 Laptop: warmed weather frame median/p95 milliseconds rain17.86/19.59, snow17.58/19.55, dry18.50/22.40. Cloud comparison clear16.80/18.19 and overcast17.46/19.28; incremental cloud GPU p95 cost1.35ms meets the provisional3ms budget. Short paused-aircraft fixtures are not sustained full-flight performance or exhaustive artifact certification.

Earlier night captures show green thresholds, red runway ends and white/yellow patterns. Current surveyed airport features/approach systems, ground-reset/runway alignment across all airports, statewide route coverage, photorealistic art, dense snowfall, icing/wet braking and authentic recorded engine audio remain incomplete. Preserve the170B physics/classic172 appearance distinction and all terrain/source precision limits below.

Use P to fly; V opens offline weather (pauses), close then P resumes; M toggles mouse look; Esc frees cursor/pauses; Q/A zoom; F/Shift+F flaps; visible Exit. No live weather service required. Current evidence lives in WindowsBuild/Flightline/Saved/Validation and Saved/Validation/EnvironmentFinal-20261026.

---
# Integration validation — 25 October 2026 (visual acceptance pending)

Supersedes the integration status below. The clean editor build and first Windows package succeeded. All 13 current engine tests passed with zero warnings/failures in Saved/Automation/Flightline/index.json; this includes the new VegetationUVStreaming regression that builds a real native mesh. Saved/environment-uv-repair-build.log records the successful repair build.

The first actual packaged weather capture exposed failed windshield and runway-lamp shaders plus uninitialized vegetation streaming UV metadata. Those findings invalidate visual acceptance of that package even though packaging succeeded. Material graph first-pin connections and runtime mesh UV metadata have now been repaired. Material regeneration completed with zero errors (two deprecated API warnings); Windows repackaging is in progress in Saved/environment-repair-package.log. NullRHI material regeneration alone does not certify SM6 shaders.

Still required: inspect fresh SM6 cook diagnostics and packaged rain/snow/dry images, night runway lights, terrain-aware moving traffic, forest vegetation, weather-menu input/cursor behavior and warmed graphics performance. The first short snow fixture had a roughly 55 ms p95 GPU hitch; do not claim sustained 60 FPS. All earlier aircraft/data fidelity limitations remain applicable.

---
# Massachusetts and weather integration — 17 October 2026 (not released)

The source integration is unfinished. Do not launch the old WindowsBuild as proof of the new scenery/weather milestone. The integrated editor module compiled, but new headless tests exposed fixture teardown errors and startup subsequently failed on invalid UObject metadata (FlightlineAircraftAudio None cast to Package). A clean UHT/module rebuild is underway; a fresh full automation pass and packaged GPU checks are still required.

Prepared offline data: all 300 MassGIS elevation tiles, 300 categorical land-cover tiles, and 300 aerial-image outputs. DEM grid spacing is 39.0625 m, with integer-metre source precision and explicit NaN outside valid source coverage. Aerial imagery is resampled 2023 photography: about 9.8 m/pixel statewide and 2.4 m/pixel in four Boston/Logan core tiles. Coverage masks and municipal coastline clipping exclude source gaps. These are not statewide photogrammetric buildings or native 15 cm imagery.

Source components now include measured terrain rendering/sampling, source-masked instanced vegetation, terrain-aware moving traffic and runway lights, original engine/wind/rain audio, GPU rain/snow, windshield water, wet asphalt, visibility haze and native volumetric clouds. Pawn has terrain callbacks and ground elevation transport connected; visual/runway alignment remains unverified. City/airport base heights use approximate common anchors; aircraft ground height uses the rendered terrain triangle. Keep those fidelity limits explicit.

Offline weather menu: V opens/closes; opening pauses flight and frees the cursor; P cannot resume with the menu open. Controls include true wind-FROM direction, speed, additional gust, turbulence, rain/snow, cloud, visibility, sea-level temperature and QNH. Existing F/Shift+F flap controls remain. Actual JSBSim wind, cosine gusts, seeded Dryden turbulence and density changes passed 48 weather/flap checks, 28 prior FDM checks, eight transport checks and 35 independent UDP integration checks. Rain/snow do not yet model icing, contaminated-runway braking or aerodynamic water accumulation. No live internet weather is used.

Latest source/build evidence: Saved/environment-clean-module-build.log (active clean rebuild), Saved/environment-connected-build.log (earlier successful integration compile), Saved/Validation/weather-integration.json, FdmRuntime/weather-validation-results.json. Do not treat crashed or absent automation reports as passes. Tools/stage_massachusetts.py snapshots checked runtime data; RuntimeDependencies now uses a recursive pattern to avoid stale enumerated-file receipts. Engine plugin dependencies can re-enable disabled Niagara; unused default roots including GLTFExporter were disabled after auditing its Interchange/HairStrands/Niagara dependency chain. Reassess these changes after stable clean-build QA.

Remaining acceptance: stable editor startup; fresh named 12-test suite; Windows packaging; actual dry/rain/snow, night runway-light and statewide terrain screenshots; runway/city/aircraft/traffic height alignment; mouse/menu controls; warmed RTX 5060 frame/GPU timing and memory with weather/clouds. Current artifacts do not establish completion of those checks.

---

# Current cockpit refinement — 13 October 2026

This update supersedes the earlier reference-cockpit baseline where details differ. That baseline's evidence and fingerprints remain historical snapshots. Current source and the top of project VALIDATION.md describe the latest package.

## User feedback incorporated

The user requested creative cockpit improvements, then identified an open-sided appearance around the side windows and continued boxiness. Online side photographs were inspected in addition to the original full-panel references. The implementation now has smaller rounded window openings, contoured molded surrounds, rubber seals, recessed panes, raised sills, window latches and hinge details. The first flat ring implementation was refined into a beveled 3D surface after the user noted that rounded cutouts alone did not remove the boxy appearance.

Yoke hubs, lower bridges and grips now use smooth superellipsoid meshes rather than small-bevel boxes. The hubs moved from local X39/Z-61 to X49/Z-37, with attached geometry and Tick's elevator translation updated together. This improves their pilot-eye placement; it is a visual proportion choice, not a measured C172 factory dimension. The main panel bottom is now Z-61 rather than -75.5, with lower fascia at -63.5, removing excess blank panel area. Added a decorative rounded glovebox and raised radio soft keys. Existing controls, physics, live atlas registration and camera limits remain intact.

New M_C172SoftTouch and M_C172ControlPlastic materials separate fine-grain matte black dashboard and molded controls from the coarse brown upholstery. Tools/refine_cockpit_finishes.py builds only those two materials using the existing CC0 normal map; no downloaded photos are used as textures. A small unshadowed footwell light approximates diffuse bounce. Full electrical/nav simulation, exact aircraft reconstruction, exterior airframe refinement and comprehensive night lighting remain outside this pass.

## Verification

Windows Development packaging succeeded: Saved/sculpted-cockpit-final-package.log. All four engine automation identities passed with zero warnings/failures: Saved/Automation/SculptedCockpitFinal/index.json.

Coverage now comprises 63 general cabin rays plus 108 side-frame rays across nine legal eye positions. Frame checks use only frame/seal triangles so seats or yokes cannot hide a missing frame. Mesh integrity checked 378 procedural components, 92,855 vertices and 137,285 triangles, including normal/tangent bases, winding and assigned project materials.

Final packaged diagnostics exited normally and saved all 29 images: 14 cabin inspections including two additional complete door-window views, six continuous-motion samples, six cockpit/stability images and three route captures. Forward, side-frame, close/oblique, extreme lean and motion views were visually inspected. Clear glass can fill the entire image at an extreme lean very close to the pane; that is an intentional window view, not evidence of an absent opaque wall. No claim of artifact-free rendering in every frame/light is made. Shape/material accuracy still needs refinement against dimensional and art references.

RTX 5060 Laptop, D3D12, 1920x1080 Epic: frame median/p95/GPU median in ms were Logan 14.45/15.46/12.45, Harbor 15.41/16.65/13.35, Downtown 16.41/17.63/14.39: about 61–69 FPS. These are short paused-aircraft rendered-route fixtures, not sustained full-flight performance. Paused mean RGB deltas were 0.373/0.401 bytes, maxima 101/53; temporal lighting/reflection variation remains measurable.

Current render reports and images: WindowsBuild/Flightline/Saved/Validation. Baseline images/source are preserved under Saved/CockpitRefinementBaseline. User screenshots and downloaded side photos are not distributed in the runtime or handoff archive.

## References and continuation

The added online photos are indexed in SourceAssets/CockpitReferences/side-reference-manifest.json with URLs and SHA256; rights are not assumed for redistribution. See C172-COCKPIT-REFERENCES.md. The C172L listing has aftermarket bubble windows; it informs door trim/latch relationships rather than requiring bubble geometry. Selkirk's 1963–1986 interior guide supports variant-specific window trim. Continue M1/M2 in PLAN.md using this update, the current source and rendered evidence; preserve the explicit 170B physics / 172 appearance distinction.


## Mouse/touchpad and direct-key controls update

Press M once to enable mouse/touchpad look without holding a mouse button. M again releases the cursor while preserving pause/flight state; Esc releases and pauses. I/K look up/down and J/L look left/right while held, with the resulting view retained when released. C/Home recenters; Q/A zooms. Existing optional RMB and numpad controls remain.

Windows packaging succeeded (Saved/touchpad-look-package.log); all four engine tests passed with zero warnings/failures (Saved/Automation/TouchpadLook/index.json), including mouse toggle/release, paused-state preservation and aircraft-transform independence. This controls-only update did not rerun the earlier graphics benchmarks or claim native touchpad-event verification.





