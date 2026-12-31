# Remaining development plan

This plan proposes continuation work in the order of the user's priorities. It records completion criteria rather than promising elapsed time without measuring asset, research and build work. The approved platform, offline runtime and controls remain the baseline.

## M0 — Reproduce and freeze the baseline

Read START-HERE, the requirements and relevant source. Verify the canonical package, installed engine/toolchain, runtime processes, exact reports and selected GPU. Preserve a source and asset checkpoint using the available repository or explicit backup workflow. Do not delete historical work to tidy the directory. Record current pilot-eye/FOV settings and default forward, close, side and motion views beside the supplied references.

Exit: the current package launches paused from another directory; all four required test identities pass; diagnostic image/report timestamps are fresh; shortcomings are logged without claiming MSFS parity. The current 13 October baseline already has these results. Inspect existing evidence before deciding whether a rerun is necessary.

## M1 — Make the cockpit proportionally convincing

Primary priority: the user repeatedly found angular shapes, see-through gaps, odd gauges and an overly close view. Establish a consistent reference board from User-C172-FullPanel, User-C172-FrontView, the dual-yoke image and the real side-cabin image. Record image-specific variants and lens/perspective uncertainty. Compare pilot eye, apparent panel width/height, arched lip profile, pillar thickness, vent location, yoke clearance and pedal/footwell depth. A strong model cannot infer hidden exact dimensions from one screenshot.

Choose original authored meshes or an appropriately licensed C172 cockpit asset with clean topology, UVs, pivots and interior shell. If considering an asset, inspect its license, configuration and scale before replacing source. Keep controls compatible with the fixed-pitch 170B unless the aircraft configuration is explicitly changed. Refine panel lip/corners, molded window frames, overhead vents, door seams/latches, yoke grip shape, pedal support and dash compass. Replace noticeable generic cube/cylinder silhouettes; use appropriate smoothing and hard edges rather than indiscriminate subdivision.

Develop UV and material scale: fine vinyl grain, painted panel roughness, metal screw/knob wear, glass with unobtrusive highlights and credible upholstered trim. Bake normals/AO only where they describe real relief; do not bake outside scenery or lighting into instruments. Connect live gauges to shared centers and inspect label/needle readability. Keep decorative systems documented without covering the cockpit in implementation warnings.

Exit: a side-by-side reference review documents improved proportions and remaining differences; no unintended opaque-shell gaps across all legal head extremes; no fallback materials, depth fighting, stretched UVs or atlas bleed; packaged daylight, oblique, close and motion checks; controls unchanged. Exact scan equivalence requires an exact source.

## M2 — Lighting and temporal stability

Compare direct sun, a shadowed panel and dusk/night. Replace the artistic bounce approximation only where measured rendered results improve. Test exposure transitions, gauge-face brightness, window/lens reflections, VSM self-shadow, TSR ghosting and fine geometric shimmer. Inspect motion continuously where UI tooling permits; six saved frames do not catch every flash. Separate atlas-refresh artifacts from lighting history and source geometry issues.

Exit: agreed reference views in each lighting condition remain readable; no severe flashing/clipping is observed; material/topology checks pass; paused RGB deltas are reported with visual interpretation. Zero byte changes are not a universal criterion for temporal rendering.

## M3 — Correct Logan and Boston geography

Audit source polygons against dated aerial/map references before adding detail. Overlay terminal, garage, hangar and tower geometry and downtown footprints; preserve courtyards. Determine whether apparent density comes from a valid building, outdated construction, an extruded nonbuilding feature or excessive height. Classify overhead walkways/jet bridges separately rather than treating them as office blocks. The existing filter does not establish an airport-boundary audit.

Build distinctive airport terminal roofs, garages, tower and jet bridges; correct skyline heights/silhouettes. Add real elevation, coastline/water, roads, airport markings and geographically plausible vegetation. Remove conflicts between baked imagery shadows/roofs and independent 3D objects where feasible. Develop material families and texture atlases by building type; reserve 4K for close assets and use streamed mips/distant LODs. Optional online photogrammetry requires an explicit decision to change the offline contract and establish service/rights arrangements.

Exit: a dated airport/top-down comparison record; errors resolved without arbitrary density thinning; independent triangulation/height checks; offline runtime check; comparison of a fixed route's visuals and performance within an agreed memory budget.

## M4 — Improve 170B flight fidelity

Keep the appearance/physics distinction explicit. Reverify certification/manual conditions, mass/CG, engine/propeller, flap notches and IAS/TIAS/TAS. Calibrate the engine/propeller map before compensating RPM/fuel flow with arbitrary aerodynamic drag. Enforce or represent usable fuel behavior if modeled. Seek airframe-specific inertias and longitudinal/lateral derivatives; label remaining proxy values.

Expand the testing matrix by altitude, temperature, weight, CG, flap and power: trimmed cruise, climb, glide slope, stall onset/recovery, control-step responses, phugoid/short-period/roll/yaw response, slip/adverse yaw and tailwheel ground handling. Use a fixed seed/initial condition, a 120 Hz baseline and step-size convergence; separate quasi-static force-curve estimates from dynamic stalls. Validate published takeoff/landing conditions and record controller assistance used in tests. Obtain instrumented flight/pilot comparison before claiming exact handling; if data is unavailable, report a bounded approximation.

Exit: source-tagged coefficients and scenario results with error/tolerance tables; reduced RPM/flow limitations; deterministic/convergence and control-sign checks pass; all unvalidated regimes listed. No invented measured derivatives.

## M5 — Model functional cockpit systems

Agree a specific aircraft/avionics configuration before implementing navigation, electrical and pitot-static systems, magnetic compass, barometric setting, circuit breakers and interactive controls. Replace NAV OFF/map-demo indications only after real navigation state exists. UI interaction must coexist with free cursor/RMB look. Systems must feed telemetry/gauges instead of decorative values.

Exit: each interactive control has defined state, effect and indication, with unit/integration tests; failures/off states behave coherently; source/manual configuration recorded. Add controller/head-tracker support only within the requested scope.

## M6 — Sustained performance and release

Measure live flight with the 4K atlas changing at 20 Hz, cockpit motion and a dense city, beyond the paused routes. Profile Unreal CPU/GPU, memory, draw calls, asset streaming and thermal/power state. Compare warmed median, p95 and worst spikes under a repeatable scenario. Optimize dominant costs: group repeated details/use instancing, LOD/culling, texture streaming/atlases and shadow/material complexity while preserving reference quality. DLSS/frame generation are options to investigate with current compatibility/licensing; they are not current features or substitutes for base-render performance.

Proposed targets to agree: sustained 1080p at ≥60 FPS where feasible; p95 ≤20 ms; headroom within 8 GB VRAM without paging; no input lag from capture; clear startup, error and exit behavior. Package cleanly, launch from an unrelated directory and verify focus/RMB release, native Exit interaction, backend cleanup, offline operation and source/licenses. Update the latest summary rather than leaving stale historical claims at the top.

Exit: accepted manual test checklist, fresh logs/reports/screenshots, source/package identity, limitations and deployment instructions. Only then claim release readiness for the agreed scope.

## Working organization

Use bounded implementation loops: select one visible/measurable defect, modify owned files, compile/check, inspect the actual render, fix observed failures and record evidence. Where the user authorizes agents, split geometry, face artwork/registration, physics research/calibration and independent artifact QA with explicit file ownership; integrate before building. Coordinate edits to shared layout files/headers. More agents or tests are not evidence of better quality.
