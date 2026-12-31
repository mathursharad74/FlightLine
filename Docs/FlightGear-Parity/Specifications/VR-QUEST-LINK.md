# Quest 3S wired PC-VR specification

Added 13 December 2026 at user request. All clauses are TARGET and all VR parent requirements are OPEN. No VR implementation, headset detection or headset test is asserted by this document. The current desktop package remains unchanged.

## VR-SETUP

The product shall support immersive stereoscopic PC VR on a **physical Meta Quest 3S connected by USB data cable using Meta Horizon Link / Quest Link**. The Windows PC renders the simulator; a floating desktop window in a headset does not satisfy this requirement. Android standalone installation, Air Link, Steam Link and Virtual Desktop are outside this wired acceptance scope. SteamVR shall not be a prerequisite for the primary Meta OpenXR path.

Use the installed Meta PC app and its active OpenXR runtime. Detect runtime/system/session readiness through supported APIs; record actual runtime name/version, headset identity and enabled extensions. Never change the user's global OpenXR runtime, firewall, driver or service settings automatically. Provide instructions when the selected runtime is incompatible. Pin Unreal/plugin/runtime/driver/headset software versions in each result; the existing project's engine version is not by itself proof of XR plugin compatibility.

The setup guide shall distinguish data-capable cable from charge-only cable, identify a USB 3.x connection as the product's wired validation target, and record the Meta USB connection test result. A lower negotiated USB rate, disconnected headset or failed test must produce a useful diagnostic; do not fabricate bandwidth from a connector's shape. Record port/cable/hub and charging behavior during the soak. A successful desktop GPU test does not prove Link compatibility on this laptop.

The packaged Windows executable shall expose an explicit Desktop/Quest USB VR launch choice (or documented launch profile). A restart, if required to change XR mode, shall be explained before it occurs. Missing headset/runtime must leave a usable paused desktop application or a clear desktop fallback choice; it must not crash, hang indefinitely or silently resume flight. Editor VR Preview is a development check, not packaged acceptance.

Keep flight, scenery and weather offline after required vendor installation/setup. No new simulator LAN listener, external weather dependency or multiplayer requirement may be introduced for VR. Meta account/setup/network behavior belongs to the vendor prerequisites and must be disclosed separately from the simulator's offline guarantee. Do not require developer-mode, passthrough-camera or experimental permissions merely to fly in ordinary PC VR.

## VR-POSE

Maintain transforms in this order: authoritative aircraft body -> aircraft-relative seated origin -> runtime tracked head -> runtime eye transforms. Predicted head pose is a presentation input, never aircraft attitude, control demand, collision impulse or solver velocity. Use OpenXR prediction/Unreal late-update support rather than smoothing or delaying head tracking with the desktop head-interpolation filter. Sample validity and pose time; invalid data is not a valid zero pose.

Provide six-degree-of-freedom seated viewing at physical scale: Unreal world-to-metres 100 for centimetre geometry unless an explicit, tested unit conversion replaces it. Use runtime-provided eye offsets/projection and the headset's optical/IPD configuration. Never estimate IPD from cockpit width. Proposed scale check: a modelled one-metre calibration bar measures within 1% in the application's world transform; this verifies units, not a user's subjective size perception. Cockpit dimensions still require variant-reference validation.

Recenter shall set seated forward direction and eye height without altering aircraft geodetic position, roll/pitch/heading, trim, velocity or encounter state. Expose the action on joystick/keyboard and in the VR menu; respect runtime reference-space-change events. Test origin rebasing and resets with head tracking active. Store seated calibration separately from desktop lean/FOV and from any in-flight save state.

The desktop yaw/pitch/lean clamps shall not restrict physical tracked head motion or artificially drag the camera back to the seat. For viewing through solid cockpit geometry, use a bounded fade/occlusion cue rather than changing the tracked eye transform. Fit the cabin at normal and leaning poses without visible exterior holes, scale distortion or eye clipping. Never reposition the real-world user through software instructions that assume an obstacle-free cable route.

Q/A and mouse wheel retain their desktop zoom behavior. In VR they shall not change optical FOV, IPD, world scale or flight controls. A separately labeled instrument magnifier may be offered with a stable focal placement and explicit close action. M/mouse look and I/J/K/L desktop head rotation shall not add rotation to tracked VR head pose; maintain separate mode bindings and show them in help.

## VR-VISUALS

Render distinct, correct left/right views with runtime projections. Review cockpit geometry, canopy glass, shadows, water, clouds, rain/snow, vegetation LOD, traffic, enemy and projectiles in both eyes under motion. No one-eye-only content, incorrect instanced-stereo transforms, doubled overlays, screen-space effects at wrong depth, near-plane clipping, cockpit holes or eye-dependent shadow leaks may remain unexplained in acceptance captures.

Instrument text, gauges, radar, controls and warning flags shall be readable on Quest 3S at the normal seated pose, not merely in a high-resolution mirror image. Test using the actual lens clarity and physical IPD configuration; allow a seat adjustment or labeled magnifier. Headset render resolution and Link encode resolution shall be recorded separately when exposed. Texture/atlas size alone does not establish in-headset legibility.

The HUD, radar tracks, world target diamond and lead cue shall use the correct per-eye projection and consistent depth. The target marker shall remain registered with the enemy during head translation and banking. Render projectiles and tracers with world depth so they never paint over the cockpit. HUD optical collimation must be implemented and tested or visibly disclosed as an approximation; a monoscopic desktop overlay is insufficient. Sun glare, exposure, transparency and reflections must remain binocularly consistent and must not obscure target/gauge identification unreasonably.

Use a dedicated PC-VR quality profile. Validate D3D12, OpenXR, stereo rendering, Lumen/Nanite/ray tracing/AA and glass combinations on the pinned engine/plugin revisions rather than assume desktop settings work unchanged. Scale expensive lighting, reflections, shadows, foliage, mirror and render resolution before sacrificing tracking cadence. Preserve an explicitly selected desktop quality profile separately. Fixed foveation or other optimizations may only be enabled when supported by the negotiated runtime/extensions; eye tracking is not a requirement.

## VR-INPUT

The attached joystick remains the primary flight controller, retaining calibration, axis signs, throttle pickup, trigger and pause safety. Quest controller movement or headset tilt shall not steer the aircraft by default. Keyboard and mouse remain usable for desktop fallback and seated support. A user shall be able to prepare, Fly, pause, recenter, edit weather, restart/free-flight and exit while wearing the headset without having to find a tiny desktop cursor or remove the headset for normal gameplay.

Implement headset-visible, depth-stable mission/weather/pause/health/exit UI, not just the existing desktop Slate overlay. Required path: joystick menu navigation plus an unambiguous select/back binding; optional Quest Touch ray selection shall invoke the same normalized actions. Define focus ownership, selection feedback and held-button consumption when entering/leaving menus. Controller loss must leave another working pause/exit path. Touch motion controls are not required to fly with a joystick.

Opening a menu pauses flight and suppresses guns; closing it never resumes. Runtime overlays, focus loss, headset removal/non-visible session, reference-space invalidity and lost tracking shall latch a pause reason, neutralize flight commands and require trigger release before reuse. Require explicit Fly after all readiness reasons clear. Do not resume merely because the headset is put back on. The renderer/compositor and valid head tracking must remain responsive while aircraft, AI, traffic and projectiles are paused.

Cockpit interactions use the same properties/actions in desktop and VR. A VR ray click must not directly change pose, fuel, damage or actuator state outside the command path. Decorative switches remain disclosed. Safety-critical pause, recenter and exit actions shall not collide with gun fire or gear bindings; provide defaults and rebinding validation. Seated posture, standing/floor-height change and controller hand switching shall not change vehicle authority.

## VR-PERFORMANCE

Baseline proposed acceptance: runtime-negotiated **72 Hz**, if exposed and supported by the actual Quest 3S/Link configuration. Optional **90 Hz** is a separate higher-performance profile, only if supported. Enumerate/record available modes; do not force an unavailable rate. At 72 Hz the frame interval is 13.89 ms; proposed p95 application CPU and GPU timing each <=12.5 ms, with p99 each <=13.89 ms. At 90 Hz use <=10.0 ms p95 and <=11.11 ms p99. These are engineering targets, not measured performance or vendor guarantees. If 72 Hz is unavailable, D-010 must define and test the replacement baseline explicitly.

Measure application CPU/GPU, compositor delivery, application frame misses, reprojection/ASW state, tracking validity and Link transport/encode/decode timing where exposed. CPU and GPU pipelines overlap: do not sum their timings as a fabricated end-to-end latency. Motion-to-photon acceptance and measurement instrumentation remain D-010 TBR; report unavailable counters as unavailable. Native cadence is the primary target. A compositor showing 72/90 Hz while the app delivers half-rate frames under ASW does not satisfy native cadence. Reprojection is a separately labeled fallback with separately recorded artifacts/results.

Run a 60-minute actual-headset flight on the RTX 5060 Laptop/8 GB and 32 GB RAM at recorded power/thermal/driver settings. Include dense Boston/Logan, scenery transitions, low altitude, moving traffic, combat, frequent head rotations, sun angles, rain and snow. Record all warm-up frames separately; proposed target after declared warm-up is <1% missed application frames and no more than two consecutive misses in the deterministic route. Record VRAM/process working set and avoid paging/VRAM thrash; retain the desktop proposed memory ceilings as initial upper budgets, with VR-specific validation under D-010. A 60-second desktop run or mirror-window FPS cannot pass this procedure.

USB Link transport is a distinct budget: record wired connection, negotiated USB test outcome and encode settings/codec/bitrate/resolution when available. Inspect fast canopy/head movement, radar text, terrain and rain for compression artifacts. Investigate dropouts independently of GPU frame time. Do not assume a USB cable is an uncompressed DisplayPort connection or that charging guarantees sufficient data bandwidth. Do not automatically raise bitrate or change global vendor settings to hide an application performance failure.

## VR-RECOVERY

XR lifecycle shall distinguish unavailable runtime, no system/headset, session ready, visible/focused running, tracking-lost, stopping and lost/exiting session states. Map runtime session/reference-space events into the application's existing pause reasons. Cable unplug/replug, Link restart, headset sleep/removal, controller loss and runtime restart shall not cause a solver teleport, stuck input, gun burst, orphan session or uncontrolled resume. Exit/retry and desktop recovery shall remain visible when XR is unavailable.

On session loss, pause on detection within the next game tick, preserve last valid aircraft state, clear transient controls and keep a responsive desktop status. Do not treat the old pose as freshly tracked. Recreate/rebind swapchains and action spaces through the supported engine/runtime lifecycle; wait for valid tracking and solver readiness, return PAUSED_READY, then require explicit Fly. If live re-entry is unsupported, offer a documented safe restart instead of pretending hot recovery works. No automatic switch to wireless transport.

Route engine, wind, radio, warnings and UI audio to the selected headset endpoint, with saved volume and explicit desktop fallback. Recover endpoint loss without restarting flight or losing pause state. Audio orientation follows the tracked head consistently; retain hearing-friendly mute/volume access in VR. Record mic behavior; microphone permission, voice commands and transmission are not prerequisites for this scope.

## VR-ACCEPTANCE

Physical Quest 3S + wired Meta Link + packaged executable is mandatory. Editor preview, another headset, mocks and monoscopic screenshots can supplement but never replace the target-device evidence. Execute V-VRSETUP, V-VRPOSE, V-VRPLAY and V-VRPERF, with per-eye captures, telemetry/runtime versions, USB result and identified headset wearer/reviewer. A human must review binocular comfort, gauge readability and motion artifacts; an automated screenshot-exists flag cannot establish them. Unavailable hardware means BLOCKED/NOT_RUN evidence and OPEN parent requirements.

Implementation order: confirm runtime/cable/plugin compatibility; add isolated desktop/VR boot and tracked camera; implement seated origin and stereo cockpit; add VR UI/joystick workflows; adapt HUD/effects/audio; profile/optimize; run recovery and hour-long physical acceptance. Preserve the current desktop build and its controls throughout. The initial scope is seated cockpit VR, without artificial camera shake/head bob; optional comfort aids shall never falsify flight dynamics or silently stabilize aircraft attitude.

## Sources and boundaries

- [Meta: Link for Unreal development](https://developers.meta.com/vr/documentation/unreal/unreal-link/) reviewed 13 December 2026: Quest 3S Link support, PC-VR behavior and active Meta OpenXR runtime setup. Development instructions are not proof of a packaged Flightline pass.
- [Meta: Windows PC requirements](https://www.meta.com/help/quest/140991407990979/) reviewed 13 December 2026: vendor PC-app/cable prerequisites. USB 3.x acceptance and numerical budgets above are Flightline targets.
- [Epic: OpenXR prerequisites](https://dev.epicgames.com/documentation/unreal-engine/openxr-prerequisites-in-unreal-engine): runtime prerequisite guidance; the current web page is not a pinned Unreal 5.8 compatibility certification. Validate the installed branch and plugins before implementation.
