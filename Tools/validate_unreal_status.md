# Unreal migration validation evidence

Updated 2026-10-13. Results below concern the Unreal project's FdmRuntime, not the earlier Godot executable.

| Suite | Status | Evidence |
|---|---|---|
| Compiled JSBSim solver, selected flight envelope | 28/28 passed | `unreal-fdm-results.json` |
| Portable child startup and live UDP protocol | 8/8 passed | `unreal-transport-results.json` |
| Real Unreal Pawn telemetry, controls/state and portable solver integration plus gauge mappings | 2/2 engine tests passed, zero warnings/errors | `../Source/Flightline/Tests/FlightlineAutomation.cpp`; runner `validate_unreal.ps1` |
| Gauge visual appearance and readability | Rendered 1920×1080 panel is readable after fixing exposure, UV orientation and competing camera writers; remaining bezel/yoke occlusion and basic geometry | `GAUGE-TEST-PLAN.md` |
| GPU moving-route performance and paused scenery stability | Moving benchmark and fresh cockpit capture completed; rendered evidence completeness 23/23 passed | Parent coordinated captures/benchmarks |
| Packaged Windows launch and runtime dependencies | Pending packaging | Must launch from unrelated working directory |

The solver run used the actual JSBSim 1.3.1 compiled C++ module. A 120-second trimmed cruise ended at 94.9748 knots and 600.296 m altitude. The test pilot climb averaged 710.21 ft/min against the selected manual target of 690 ft/min with a 105 ft/min tolerance. Power-off lift-curve estimates were 57.87 / 56.02 / 54.02 / 51.93 MPH for 0 / 10 / 20 / 40 degree flaps against manual targets of 58 / 56 / 54 / 52 MPH; this is a force-curve test, not a dynamic stall certification. Approximate derivatives and propeller coefficients remain inherited/calibrated proxies rather than measured Cessna 170B flight-test data.

The transport run started the portable runtime from `C:/Windows/System32`, verified reset acknowledgement and duplicate-reset idempotence, paused simulation time, sequence progression at approximately 119 Hz and graceful shutdown.

The executed Unreal automation uses real engine actors and real `ApplyTelemetry`, `Reset`, `Pause`, head components, `Tick`, process and UDP paths. Its NullRHI run verifies logic only; it does not establish rendered gauge quality, GPU performance, cursor/focus behavior or packaged asset availability. Those require separate rendered and packaged checks. Do not count an implemented test as passed until its engine report is produced.




Latest rendered repeat-frame measurements after the fresh capture: mean absolute RGB deltas 0.18585 and 0.18811 on the 0–255 byte scale; maximum channel deltas 24 and 37. About 40.3–40.5% of pixels changed by at least one byte. This is low-amplitude temporal variation, not pixel-identical output. These captures inspect one daytime scene; dusk and other cockpit lighting conditions remain untested.

Final scripted moving-route benchmark at 1920×1080, RTX 5060 Laptop GPU / D3D12: Logan frame median 8.01 ms / p95 8.70 ms and GPU 6.38 / 6.80 ms; Harbor frame 9.25 / 10.04 ms and GPU 7.69 / 8.11 ms; Downtown frame 9.92 / 11.71 ms and GPU 8.39 / 9.81 ms. Each route used 5 seconds warmup and 5 seconds measurement, followed by an actual scene PNG. Screenshots show migrated extruded Boston buildings and aerial ground with procedural facades; photogrammetry-grade scenery is not present. An earlier capture job crossed PC suspension and was correctly rejected as incomplete. A fresh 25.11-second capture produced six current 1920×1080 PNGs and two actual paused-frame comparisons. All 23 rendered evidence completeness checks passed. That count establishes evidence presence and numeric validity, not photorealism or exhaustive long-duration stability.

