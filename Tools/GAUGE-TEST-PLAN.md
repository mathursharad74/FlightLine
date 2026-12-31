# Cessna 170B gauge visual validation

Status: pending Unreal rendering. Earlier Godot functional checks do not establish visual accuracy. User reported odd-looking gauges; this remains a migration acceptance requirement.

1. Compare instrument placement, bezel proportions, numerals, tick intervals and needle profiles against the vintage 170B manufacturer manual Figure 1. Choose a stated panel/year configuration; do not claim every 170B had an identical panel. Reference scans are for inspection, not redistributed cockpit textures.
2. Airspeed is MPH. Verify white arc 52–100, green 58–140, yellow 140–160 and red limit 160 against the selected manual/certification references. Check needle mapping at 0, 52, 58, 100, 140 and 160 MPH with known telemetry, independently of simulated flight.
3. Validate altimeter multiple hands and pressure setting, VSI zero/sign/range, heading north wrap, attitude bank/pitch motion, tachometer RPM and fuel units. Synthetic oil/fuel indications must be explicitly identified until actual sensors are connected. No reversed attitude cues or hands.
4. Capture default pilot eye and close-up images at 1920×1080 and 2560×1440; inspect readable numerals, center alignment, no stretched faces, atlas bleeding, clipping, floating needles or overlap. Right and left views and extreme permitted lean must not reveal intersecting faces/yokes.
5. Capture daylight, shadowed cockpit and dusk. Control exposure; preserve readable gauge faces without emissive glow, washed-out glass, reflection streaks obscuring markings or excessive roughness.
6. Pause telemetry and head motion. Compare frames after settling; inspect flicker, aliasing and temporal ghosting. Resume: needles move smoothly at render rates 30/60/120 Hz with no drift from telemetry or stale cached reading.
7. Mouse/keyboard head movement must never alter aircraft attitude or instrument telemetry. Recenter restores the same pilot eye, including after zoom/lean; focus loss releases captured mouse.

Evidence: saved screenshots plus telemetry fixtures, engine/version/render settings and pass/fail notes. Acceptance requires actual Unreal viewport and packaged Windows checks, not just script syntax or geometry counts.
