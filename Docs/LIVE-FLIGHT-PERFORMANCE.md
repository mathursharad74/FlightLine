# Live-flight stutter investigation — 26 October 2026

The previous short paused-aircraft graphics fixtures did not cover full scenery refreshes during flight. A new diagnostic flag, -FlightlineLiveFlightBenchmark, flies actual trimmed JSBSim westbound from Logan with no user input; a diagnostic-only foreground bypass permits unattended measurement. It records wall-clock frame median/p95/p99/max, >100/250ms counts, aircraft distance, solver state and per-component game-thread work. Default 240 seconds crosses a 10 km terrain boundary. Startup and first 10 seconds are excluded. Normal focus-loss pause remains unchanged.

The original synchronous editor-game four-minute baseline covered approximately 12 km and measured 29 frames over250ms, worst 3734 ms. GPU frame maximum stayed below 17 ms. Terrain decode/mips/DEM/geometry, road JSON/filtering/geometry and vegetation masks/candidates were being prepared synchronously during flight.

The repair moves immutable data preparation to worker futures without accessing UObjects or ground callbacks off-thread. Main-thread vegetation/road construction is time-sliced, road geometry commits in bounded chunks, existing scenery remains until replacements are ready, and terrain commits at most one prepared tile per frame. Traffic keeps moving while routes load and caches parsed tiles. Rebasing is budgeted and skips unchanged actor transforms. Terrain resolution, planting radii, caps and source exclusions remain intact.

All 15 engine tests pass with zero warnings. The first repaired editor-game flight reduced >250ms frames from 29 to 3; worst 855 ms. Packaged 240 s flight then measured a 300 ms maximum and 3 frames over250ms. Logs confirmed GC marking/purge did not coincide with the residual stalls. A CPU trace isolated ~989 ms in game-thread frame synchronization, with render-thread waiting while actual scene rendering was only 16.9 ms. A controlled render-command-pipe experiment is in progress; no unmeasured GC interval or experimental incremental reachability toggle is being shipped.

Evidence: Saved/Validation/live-flight-baseline.json, live-flight-streaming.json, live-flight-packaged.json; Saved/live-flight-*-runtime.log; Saved/HitchTraceAnalysis. Current actual package is WindowsBuild/Flightline.exe. Recheck current final evidence before treating the investigation as complete.

A controlled 90-second repeat using r.RenderCommandPipeMode=0 completed actual 4.52 km JSBSim flight with zero frames over 50 ms (maximum 36.84 ms, median 17.33 ms, p95 21.15 ms). This selects individual render tasks instead of named render-command pipe synchronization; scene quality, hardware ray tracing and terrain resolution are unchanged. The scheduling setting is applied in Pawn BeginPlay after RHI initialization, gated off for NullRHI. Putting it in early SystemSettings was rejected by launch QA: its UE5.8 change callback reads an uninitialized shader platform and asserts. Final 240-second package verification is pending.



10 November 2026 correction: longer-flight and launch checks rejected the render-command-pipe experiment because of crashes and inconsistent results. The joystick package removes the runtime override and uses Unreal default scheduling. The short 90-second result above is experimental, not the shipping configuration or proof that all stutter is resolved.
