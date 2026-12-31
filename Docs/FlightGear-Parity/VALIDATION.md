# Requirement-linked validation

No new acceptance passes are asserted by this plan. Existing20 Unreal tests remain regression gates, not proofs of143 new criteria. Each implemented slice must map to specific IDs and produce current evidence.

## Evidence record

Required fields: requirement_id, status, scenario, source_revision, binary_sha256, data_manifest_sha256, reference_version/configuration, timestamp_utc, environment(adapter/RHI/resolution/quality), seed, input_method, measurements/units/tolerances, report_path, screenshot_paths, exit_code, reviewer and limitations. Physical input, synthetic input, deterministic logic tests and runtime visual inspection are different evidence classes. Preserve failures and observed limits. Reports without required identities, no fresh timestamp, wrong binary or absent images fail acceptance.

## Test pyramid and observable gates

1. Pure tests: geodesy/heading wrap/unit conversions, schema/datums, nav geometry, filters, controller modes, source footprint/coverage and input/actuator signs. Numerical physics fixtures use source-matching weight/CG/weather.
2. Integration: actual JSBSim process/UDP/reset IDs/heartbeat and shutdown; systemâ†’instrument bindings; tile worker/handoff cancellation; airport runway/collision; property API and replay. No fake solver-state injection counted as a flight test.
3. Packaged player workflows: menu/start/calibrate/Fly/free cursor, cold start/taxi/takeoff/navigation/approach/landing/shutdown; weather/fault/reset/retry; real route following via normal input actions. The driver must not alter aircraft pose or force outcomes. Optional online modes get separate explicitly enabled fixtures.
4. Visual review: matched-reference front/side/rear/overhead/footwell/lean views, day/night/rain/direct/edge/away sun, moving aircraft and streaming seams; inspect actual SM6 package on target GPU. Count screenshots and confirm timestamps before inspecting, but existence alone never passes art quality.
5. Performance/reliability: warmed60min mixed route with logged median/p95/p99/max, hitch time/location and game/render/GPU/worker breakdown; memory/cache trend; dense airport, mountain and state-border cases. Repeat release-critical long routes after applicable streaming/coordinate changes, not every prose edit.

Proposed target is1920Ã—1080 on RTX5060Laptop8GB/32GBRAM: median<16.7ms,p95<22ms,p99<33ms; no recurring>250ms streaming stalls; VRAM<7GB,RAM<24GB. Record actual hardware and power/quality settings. These are acceptance goals, not guaranteed frame rates. Do not disable unstable engine features globally based on one short benchmark; prior render-command scheduling experiments crashed or varied over longer runs.

## Closure and token-efficient reporting

Keep requirements.json authoritative. Query only affected domain/status/ID. The auditor emits counts, open IDs and invalid evidence; it must exit nonzero for an incomplete release-check. Completion requires every required row CHECKED plus evidence validation; a status change alone is insufficient. Avoid repeating old chronology: each progress update states completed IDs, fresh evidence, blocking gaps and the next dependency. Write the next-agent handoff from STATUS.json and current data/package manifests.

## Quest 3S wired VR acceptance extension

Execute V-VRSETUP, V-VRPOSE, V-VRPLAY and V-VRPERF in Specifications/VERIFICATION.md for VR-01..20. Tests require the actual Quest 3S on USB Meta Link and the packaged Windows binary. Preserve per-eye captures, physical head/joystick observations, runtime/USB metadata and CPU/GPU/compositor/transport logs. All are planned/NOT_RUN in this requirements update. No desktop evidence or simulated headset closes these rows.
