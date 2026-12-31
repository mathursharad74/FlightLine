# Flightline Unreal Windows prototype

Updated 13 October 2026. Unreal 5.8.3 Windows Development build: WindowsBuild/Flightline.exe. Keep the Engine and Flightline folders beside it. Unreal Editor is not required to play.

Starts paused above Logan. P resumes. The mouse cursor stays free by default. Hold right mouse to look; release it to restore the cursor. Esc frees the cursor and pauses. The upper-left Exit button closes the game.

Q zooms in; A zooms out. Matching on-screen buttons change zoom by five degrees. Mouse wheel also zooms. View range is 40–105 degrees, initially 85. C/Home recenters the view. Shift+wheel leans; Page Up/Down adjusts eye height; Numpad 4/6/8/2 moves the view.

Arrows control the yoke (Down pitches up); W/S throttle; Z/X rudder left/right; Space brakes; F/Shift+F flaps; brackets trim. R resets airborne; T resets on runway. Losing focus pauses flight. A is now reserved for zoom; rudder has moved to Z/X.

The classic analog cockpit is based on Cessna 172 photographs, with a continuous arched panel and padded glare shield, molded pillar vents, a denser six-pack/navigation layout, physical radio knobs and breaker rows, full rounded yokes, treaded pedals, shaped upholstered seats and shadowed panel lighting. The 4K live atlas is aligned through shared layout coordinates. A connected cabin shell supplies the floor, firewall, sidewalls, smoothly curved headliner and matching rear bulkhead. Rounded panel, padded dashboard, pedestal and door trim replace sharp box edges. Procedural tubes preserve control and pillar shapes; corrected normal/tangent bases reduce shading artifacts. Window panes and instrument lenses add subtle reflections. The 1 cm near clip setting keeps nearby cabin surfaces visible during head lean. It is a photo-referenced approximation, not an exact reconstruction of a specific aircraft. Radio/GPS displays and the compass housing are visual only; navigation indicators display OFF, and the flight clock shows elapsed simulation time; turn coordinator is an approximate bank cue. Flight dynamics remains the existing stock 145 hp Cessna 170B approximation. See C172-COCKPIT-REFERENCES.md and C170-SOURCES.md.

DirectX 12, SM6, Lumen, virtual shadow maps, Nanite city meshes and TSR; default 1920x1080 Epic quality. Boston includes aerial imagery, corrected building outlines and courtyards, Logan runways and airport props. Detailed terminal models, terrain elevation and individual building facades remain incomplete.

Included portable Python/compiled JSBSim physics communicates exclusively through 127.0.0.1 UDP. No internet service or inbound LAN access is required. See FdmRuntime/README.md. Preserve third-party license and source notices when distributing.

See VALIDATION.md for checks. Source builds require Unreal 5.8, Visual Studio 2022 Build Tools and Windows SDK; run Build-Unreal.ps1 -Package. WindowsBuild is the current package; differently named build folders are older snapshots.




