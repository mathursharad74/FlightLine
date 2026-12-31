# Verified Windows environment build — 26 October 2026

WindowsBuild/Flightline.exe is the current successfully packaged Development build (Saved/environment-final-package.log). All14 engine tests passed; one warning is Unreal Editor home-screen HTTP connectivity timeout, traced to Editor/MainFrame/HomeScreen, not a game weather/network dependency. The expanded Pawn regression checks menu pause/free-cursor and recapture guards. Material import completed with zero errors and two API deprecation warnings.

Five actual packaged D3D12 1920x1080 fixtures exited0: weather, menu, forest, moving traffic and cloud comparison. Their logs Saved/final-*-runtime.log contain no shader compilation failures, fatal errors or vegetation UV streaming ensure. Inspected captures show windshield rain/exterior streaks, sparse falling snow, visible volumetric clouds, readable weather menu, actual source-masked trees/shrubs and vehicles on mapped road ribbons. Menu JSON confirms pause, released cursor, visible controller cursor and resume/recapture guards. Physical touchpad/keyboard event delivery still needs user review; these tests invoke actual handlers.

Traffic showed150 simulated/134 visible cars, about40,770m aggregate actual arc travel in30s. Road widths are approximate and junction simulation is absent. Forest fixture showed104 trees/45 shrubs/47 grass instances, without moving the aircraft; this establishes rendering, not photorealistic forest quality. Statewide coarse aerial imagery is visibly blurred near ground; foliage and building assets remain a prototype.

RTX5060 Laptop: warmed weather frame median/p95 milliseconds rain17.86/19.59, snow17.58/19.55, dry18.50/22.40. Cloud comparison clear16.80/18.19 and overcast17.46/19.28; incremental cloud GPU p95 cost1.35ms meets the provisional3ms budget. Short paused-aircraft fixtures are not sustained full-flight performance or exhaustive artifact certification.

Earlier night captures show green thresholds, red runway ends and white/yellow patterns. Current surveyed airport features/approach systems, ground-reset/runway alignment across all airports, statewide route coverage, photorealistic art, dense snowfall, icing/wet braking and authentic recorded engine audio remain incomplete. Preserve the170B physics/classic172 appearance distinction and all terrain/source precision limits below.

Use P to fly; V opens offline weather (pauses), close then P resumes; M toggles mouse look; Esc frees cursor/pauses; Q/A zoom; F/Shift+F flaps; visible Exit. No live weather service required. Current evidence lives in WindowsBuild/Flightline/Saved/Validation and Saved/Validation/EnvironmentFinal-20261026.

---
# Environment integration validation — 25 October 2026

The repaired Windows Development package completed successfully (Saved/environment-repair-package.log). All 13 engine tests passed with zero warnings/failures in Saved/Automation/Flightline/index.json. Later road/precipitation refinements are still in progress and require another affected build/validation pass.

Actual packaged D3D12 1920x1080 captures after the material/UV repairs contain no failed-material shader messages or vegetation UV streaming ensure. Windshield rain is visible. Exterior snow and cloud visibility remain unresolved; loaded materials and instance counts are not visual acceptance. The first snow p95 GPU hitch did not recur. Short paused-aircraft weather fixtures measured frame median/p95: rain 18.45/19.82 ms, snow 18.28/20.21 ms, dry 18.75/20.51 ms. These are not sustained flight results.

Three night captures show green threshold, red end and white/yellow light patterns. Published-current airport features, full approach systems and visibility at all distances remain unverified. Terrain-aware traffic reported 150 simulated/148 rendered cars and 40,773 m aggregate real arc travel in 30 seconds. Its road-level capture exposed overly blurred ground imagery; mapped road surface refinement is underway. Forest vegetation, menu layout/input, statewide terrain routes and cloud cost still need packaged checks.

Evidence snapshot: Saved/Validation/EnvironmentRepair-20261025. Runtime logs: Saved/packaged-weather-repair-runtime.log, Saved/packaged-runway-repair-runtime.log, Saved/packaged-traffic-terrain-runtime.log. Older evidence below describes historical packages.

---
# Current validation — sculpted cockpit and side windows, 13 October 2026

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


---
## Previous reference-cockpit validation, 13 October 2026

Current Windows package: WindowsBuild/Flightline.exe. Final Windows Development packaging succeeded (Saved/reference-cockpit-release-package.log). All four editor automation tests passed with zero warnings/failures (Saved/Automation/ReferenceCockpitRelease/index.json): gauge calibration, opaque cabin coverage, render mesh integrity, telemetry/reset and independent view controls.

The user-supplied classic-panel references now guide a continuous arched panel, swept padded glare shield, molded pillar vents, fuller rounded yokes, treaded pedals, dense analog/navigation layout, physical radio knobs and circuit-breaker rows. Shared layout coordinates align the 4096x2048 live atlas with physical bezels. Added elapsed simulation timer and backed switch/control placards; moved RPM clear of the breaker row. Navigation faces retain OFF flags. Radio/GPS artwork and compass housing are decorative; dynamics remains the approximate stock 145 hp 170B model. This is an original photograph-based reconstruction, not an exact aircraft scan or fully modeled 172 avionics system.

Rendered iteration found and corrected two issues on the new glare shield: nearly coincident lip/deck surfaces, and an unseeded material cache which left the engine checkerboard material assigned. Lip and deck now meet at one boundary with matching normals, and both sections explicitly receive the vinyl material. RenderMeshIntegrity now checks that every visible procedural section has a project cockpit material, preventing this missing-material regression. It also checks winding against Epic GenerateBoxMesh, finite data, indices, nondegenerate triangles and orthonormal shading bases. Final inspection: 341 procedural components, 72,593 vertices, 101,959 triangles. Cabin coverage checks 63 opaque rays from nine legal eye positions.

Final packaged runs exited normally and saved all 27 images: twelve cabin views including FOV40 close-up, FOV60 oblique, FOV105 wide, roof/floor/rear and extreme lean; six samples from a continuous 30-second head/airframe/zoom sweep; six cockpit/paused-stability images; three route images. Reviewed close/oblique and forward/down views confirm aligned bezels, visible placards, the electrical bezel and corrected glare-shield material. The earlier cabin and motion views retain the sealed shell. These samples do not establish zero artifacts in every frame or lighting condition; fine seam highlights and temporal lighting variation remain possible. Reports/images: WindowsBuild/Flightline/Saved/Validation.

RTX 5060 Laptop GPU, D3D12, 1920x1080 Epic quality, Lumen/SM6/VSM/TSR. Each scripted route has five seconds warmup and five seconds measurement:

| Route | Median frame ms | P95 frame ms | Median GPU ms |
| --- | ---: | ---: | ---: |
| Logan | 14.10 | 15.31 | 12.04 |
| Harbor | 15.28 | 16.48 | 13.27 |
| Downtown | 16.31 | 17.77 | 14.39 |

Approximately 61–71 FPS by median frame time. These are short rendered-scene tests with paused aircraft, not a sustained live flight with continuously changing instrument textures. Background workload and thermal state affect results.

Q/A zoom, default free cursor, right-mouse look, Esc release/pause and Exit are retained. Automation exercises cursor/view state; the earlier interrupted native Exit click verification is not represented as passed here. The updated normal build is reopened paused for user inspection after diagnostics.

---

## Previous smoother-cockpit validation, 13 October 2026

Current package: WindowsBuild/Flightline.exe. Windows Development packaging succeeded. Final editor automation: 4/4 succeeded, no failures or warnings (Saved/Automation/SmoothCockpitFinal/index.json).

Replaced faceted headliner strips with a single smooth 48-step curved roof and matching rear crown. Rounded panel, dashboard lip, pedestal and trim replace sharp box profiles. Tubes are built directly in cabin coordinates to preserve shape under nonuniform parent scaling. Removed the unphysical upper windshield shoulder fins and overlapping dashboard deck/lip surface. Cushion cap normals, seam normals, winding and tangent bases were corrected; edge UVs now use perimeter/height instead of stretched planar mapping. Glass reflections were restrained; additional indirect-light approximation keeps the roof readable. The live instrument atlas is now 4096x2048, with consistent coordinate/font/stroke scaling.

RenderMeshIntegrity inspected 222 procedural components, 38,219 vertices and 53,385 triangles. It checks finite data, valid indices, nondegenerate triangles, orthogonal shading bases and Unreal winding. The winding convention is independently checked against Epic's GenerateBoxMesh reference. OpaqueCabinCoverage retains 63 ray checks from nine legal eye positions; windshield header targeting uses the fixed cabin mount rather than a movable yoke hub.

Final packaged runs: twelve cabin inspection images at FOV40/60/105 including roof, floor, rear, oblique/close panel and extreme head lean; six screenshots from a continuous 30-second head/airframe motion and zoom sweep; six normal cockpit/stability screenshots; three route screenshots. All 27 files saved and each process exited normally. Reviewed views show corrected instrument alignment, smoother silhouettes, restored surface lighting, clear glass and improved trim texture mapping. These samples do not prove artifact absence for every frame, lighting condition or flight. Small temporal lighting/shadow changes and fine seam highlights remain possible. Overall aircraft-specific detail and dimensions remain photograph-based approximations; radios are visual only and flight dynamics remains the approximate 170B model.

Final RTX 5060 Laptop GPU/D3D12/1920x1080 route performance (five seconds warmup, five seconds measured per route):

| Route | Median frame ms | P95 frame ms | Median GPU ms |
| --- | ---: | ---: | ---: |
| Logan | 13.88 | 15.05 | 11.83 |
| Harbor | 15.34 | 16.58 | 13.21 |
| Downtown | 17.13 | 18.29 | 14.87 |

Approximately 58–72 FPS by median frame time. Background desktop activity and thermal state can affect these short measurements. The benchmark is a scripted paused-aircraft scene/camera test; it does not measure a long live flight with continuously changing instrument textures. Reports and screenshots: WindowsBuild/Flightline/Saved/Validation.

Q/A zoom, Z/X rudder, free cursor, right-mouse look and Exit are retained. The interrupted native button-click check from earlier work remains separate from these rendering checks. Test processes exited before reopening the current build paused for user review.

## Earlier validation history

# Validation — 13 October 2026

Unreal 5.8.3 Windows Development packaging succeeded. Packaged capture and benchmark runs exited normally from C:\Windows\Temp, with the packaged FdmRuntime/backend.py process confirmed. Both sockets bind to loopback. Firewall-denied operation was not separately exercised; no firewall rule was added during these tests.

Editor automation: 2/2 tests. Physics: 28/28 checks. Transport: 8/8. Geometry: 8/8. Packaged rendering evidence: 23/23 completeness checks. These counts do not certify aircraft handling or visual fidelity.

Actual packaged RTX 5060 Laptop GPU, D3D12, 1920x1080 route measurements:

| Route | Median frame ms | P95 frame ms | Median GPU ms |
| --- | ---: | ---: | ---: |
| Logan | 9.51 | 10.61 | 7.97 |
| Harbor | 11.84 | 12.74 | 10.10 |
| Downtown | 12.54 | 13.48 | 10.84 |

Approximately 80–105 FPS by median frame time. Each route used five seconds warmup and five seconds measurement. This is moving-camera scene performance, not an endurance flight or 4K test.

Six actual cockpit/paused screenshots saved. Paused mean RGB byte differences were 0.166 and 0.065 on a 0–255 scale, with maxima 11 and 29. Temporal rendering is not pixel-identical. Instruments are upright; lower instruments remain partly obscured by approximate yokes. No comprehensive nighttime or long-duration flashing guarantee is claimed.

Reports and screenshots: WindowsBuild/Flightline/Saved/Validation. Source checks: Tools/unreal-*-results.json, Saved/Automation/Flightline, Saved/Flightline-geometry-validation.json. Flight dynamics remains an approximate 170B model; exact pilot-validated handling is outstanding.

## Wider view, mouse release and building correction

Default and recentered cockpit FOV is now 85 degrees (previously 68). Esc releases the cursor, cancels mouse look, clears yoke/rudder input and pauses flight. P explicitly resumes. Esc always releases the cursor. The two Unreal automation tests passed with release/pause/recenter assertions. Desktop cursor behavior still merits a hands-on check.

Building source audit found courtyard holes flattened into solid building parts and mobile/elevated/ruined/foundation/construction features treated as buildings. Corrected source excludes 266 such records pending category-specific models; preserves all 333 courtyard holes in 15,832 exterior parts; restores detailed outlines. This does not arbitrarily thin legitimate downtown buildings. All four courtyard tests and eleven geometry checks pass, including emitted OBJ roof area. Municipal parts are not separate real buildings. Current airport perimeter/imagery reconciliation and detailed terminal models remain outstanding.

Corrected scene imported successfully and WindowsBuild-WideView packaging succeeded. The packaged wider-view cockpit capture run completed with six 1920x1080 screenshots. Benchmark performance from the earlier build is not a measurement of this corrected build.


## Classic cockpit and zoom update

The current package is WindowsBuild/Flightline.exe. Classic 172 photographic references informed the cream panel, circular recessed gauges, radios, rounded yokes, interior trim and upholstery. Six 2K CC0 Poly Haven texture maps were imported with normal and roughness materials. The aircraft physics remains the approximate 170B model. The cockpit is not an exact aircraft reconstruction; radio displays are visual only and the turn instrument is a bank cue.

The latest two Unreal automation tests pass (2 succeeded, zero failures or warnings). They include zoom direction, 40–105 degree bounds, finite input handling, 85-degree recenter, right-mouse capture/release and Esc pause/release behavior. Q decreases FOV (zoom in); A increases it (zoom out). Z/X now controls rudder. The upper-left buttons provide five-degree zoom steps and Exit. Cursor capture occurs while holding right mouse; ordinary flight keyboard input also works with the cursor released.

Packaging succeeded and the corrected cockpit capture run exited normally. Six screenshots were saved at 1920x1080; instrument faces were visually checked against the physical bezels. Paused repeat mean RGB byte deltas were 0.324 and 0.322, maxima 32 and 30. Temporal antialiasing/light convergence prevents pixel-identical frames; this is a brief rendering check, not long-duration endurance validation.

The latest moving-camera benchmark of the new cockpit/lighting, before the final face-width alignment adjustment, measured Logan median frame 12.06 ms (GPU 10.34), Harbor 13.58 ms (GPU 11.73), Downtown 14.84 ms (GPU 13.02), approximately 67–83 FPS. Each route used five seconds warmup and five seconds measurement. Subsequent face alignment and button positioning were not separately benchmarked.

A native desktop inspection confirmed the visible free cursor and zoom control. User mouse activity interrupted the button interaction test, so actual Q/A key interaction and clicking Exit remain unverified on the desktop. Button placement was moved to the upper left after the inspection found display scaling could crop the right edge of an oversized window. Test processes were stopped and the simulator was left closed. Logical automation does not replace that remaining hands-on interaction check.

## Connected cabin shell — final validation

The current WindowsBuild package rebuilt successfully after the enclosure and quality changes. The custom procedural cabin includes floor/firewall, continuous sidewalls, curved headliner with sealed windshield header, rear bulkhead and deliberate framed windows. Shaped upholstered cushions replace stretched seat spheres. Window panes, instrument lenses, fine panel/headliner grain and indirect cabin fill were added. Instruments and matching physical bezels were raised toward the glare shield; radio surround alignment was corrected. Ten single-mesh torus bezels replace 320 separate cylinders, reducing component count by 310; this count reduction alone does not establish an FPS gain.

Final editor automation: 3/3 succeeded, zero failures or warnings (Saved/Automation/CabinFinal/index.json). New OpaqueCabinCoverage checks the actual opaque procedural triangles with 63 rays from default eye and eight legal lean corners. Glass/lenses are excluded. Coverage samples roof, floor, front footwell, lower sides, lower rear and windshield header; it is not a proof of all possible sight lines.

Final packaged runs exited normally: ten cabin inspection screenshots at 105-degree FOV; six normal cockpit/stability screenshots; three route screenshots. The cabin sequence includes left/right, rear, floor, roof and extreme head lean. Rear diagnostic views use 180-degree yaw beyond the normal user yaw limit to inspect hidden geometry. Visual review found no unintended exterior opening in the reviewed opaque shell surfaces. Looking directly through a nearby side window can fill the entire frame; this is an intended aperture. Footwell/seat shading remains quite dark in the daylight exposure and overall proportions/details remain a custom approximation rather than measured factory geometry.

Actual RTX 5060 Laptop GPU, D3D12, 1920x1080 final route measurements:

| Route | Median frame ms | P95 frame ms | Median GPU ms |
| --- | ---: | ---: | ---: |
| Logan | 13.19 | 14.48 | 11.30 |
| Harbor | 17.47 | 19.44 | 15.63 |
| Downtown | 17.71 | 20.11 | 15.68 |

About 56–76 FPS by median frame time, five seconds warmup and five seconds measured per route. These short samples include ordinary scheduling/background desktop variability and do not prove an improvement over previous runs. Cabin capture elapsed 52.64 seconds, benchmark 31.18 seconds. Paused repeat mean RGB byte changes were 0.428 and 0.373 (maxima 69 and 68); temporal rendering remains non-identical, and long-duration endurance/nighttime stability remains untested.

Reports and images are in WindowsBuild/Flightline/Saved/Validation. All test simulator/backend processes exited, leaving the simulator closed. Q/A zoom, free cursor and Exit implementation are retained; this cabin update did not repeat the interrupted native button-click verification described above.








## Joystick package — 10 November 2026

The Windows Development package rebuilt successfully. All 17 Unreal tests passed with zero warnings, including Flightline.Controls.JoystickMapping and Flightline.Input.JoystickControlSafety. A fresh packaged -FlightlineJoystickValidation run exited 0 and read the attached Logitech Extreme 3D Pro (046D/C215) in 570/570 samples; maximum USB call duration 0.464 ms on the input worker, final sample age 6.6 ms. Inspected the actual packaged joystick-status.png: connected status and cockpit rendered.

No button presses or full physical deflections were observed in this unattended run. Rudder was a constant +0.539, throttle 0; release stick/twist and use paused F9 center calibration before flight. Do not interpret unattended sampling as full hardware calibration or flight validation. See JOYSTICK.md. The unstable render-command-pipe experiment was removed; default Unreal scheduling is restored. This validation does not establish that all earlier scenery stutters are fixed.
# Fighter Windows release — November 2026

The rebuilt canonical Windows package succeeded (`Saved/fighter-release-package.log`). Fresh Unreal automation passed all 18 tests, with zero failures and warnings. The fighter FDM regression checked 60 seconds of trimmed flight, input directions, turbine thrust/augmentation, gear and speed brakes, weather and a stopped runway reset. C170B regression files still explicitly select the historical model.

The packaged game launched from an unrelated working directory and exited normally for joystick, cockpit views and live flight. The actual Logitech Extreme 3D Pro was connected in 318/318 samples; unattended capture did not exercise physical travel/buttons. The default cockpit showed 300 KIAS and 5,000 ft. Checked the packaged HUD and panel at the normal pilot view and separate downward and right views. The cockpit remains a prototype, with simplified console/seat geometry and incomplete avionics. These views do not establish artifact-free rendering at every camera pose.

The 30-second westbound live test covered 4.77 km, solver ready throughout the measured endpoint. On RTX 5060 Laptop, after excluding 10 seconds of warmup, median/p95/max wall-frame time was 13.49/14.60/15.91 ms with no measured frames over 50 ms. This short route does not establish statewide or long-flight stutter behavior. Fresh evidence is in `Saved/Validation/fighter-release-*` and `Saved/Validation/fighter-fdm.json`. Current controls: [FIGHTER.md](FIGHTER.md).

---

# Guns-only player loop — November 2026

Canonical Windows packaging succeeded (`Saved/player-loop-playable-package.log`). All 20 Unreal tests passed with zero warnings (`Saved/player-loop-playable-automation.log`), including enemy mesh/material/winding, radar sector limits, swept hits, hostile fire, win/loss, moving-shooter launch velocity, gravity, drag, wind and a lead-solution intercept with a turning target. The fighter dynamics regression and eight transport checks passed after the telemetry additions.

The packaged closed-loop test pilot detected and locked the single 0.86 km contact, drew HUD track/lead/tracer, banked 14.25°, and used the same joystick trigger mapping as normal play. It won with four hits out of 14 rounds while the opponent changed heading by 5.06°. The last tested round inherited 165.33 m/s of aircraft speed and had 1,030 m/s muzzle-relative speed. These are simulated test inputs, not a claim that the attached physical joystick was moved. Evidence is in `Saved/Validation/PlayerLoop-Acceptance/unreal-dogfight.json`. Earlier three-hit runs caught the moving-target limitation and are retained separately.

The visual review uses 19 cockpit viewpoints, including lean extremes, controls, rear, overhead, and three matched direct/edge/away sun views, plus three external views of the clean F-16. Iteration fixed the material-usage fallback, hidden center controls and nearly invisible enemy canopy; added legible HUD numerics and visible ownship wings. The photo-based reconstruction retains simplified avionics and surface detail. The radar, adversary maneuvers and damage rules are gameplay approximations. See [DOGFIGHT.md](DOGFIGHT.md), [F-16 cockpit references](F16-COCKPIT-REFERENCES.md) and the [dynamics audit](F16-DYNAMICS.md).

---

