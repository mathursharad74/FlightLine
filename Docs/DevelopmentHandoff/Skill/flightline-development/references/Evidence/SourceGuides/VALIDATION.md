# Current validation — reference cockpit, 13 October 2026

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

Final RTX5060 Laptop GPU/D3D12/1920x1080 route performance (five seconds warmup, five seconds measured per route):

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


