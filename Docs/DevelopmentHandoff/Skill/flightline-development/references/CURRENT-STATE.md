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



