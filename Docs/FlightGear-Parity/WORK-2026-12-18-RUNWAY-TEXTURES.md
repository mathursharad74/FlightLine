# Runway surface detail, 18 December 2026

Baseline playable executable: 10b64f6acb0e8b742d8ef76acbf25ddad148cf7dffee374e954e2ecae595810c. Keep the accepted package intact until actual candidate acceptance.

## Visual reference and independent assets
User requested Microsoft Flight Simulator runway image research. Reviewed online image-search results for MSFS and the REX Real Global Airport Textures gallery (https://rexsimulations.com/airporttextures.html), particularly aggregate, paving repairs and touchdown rubber. These are third-party MSFS examples, not all default MSFS. Original deterministic textures only; no proprietary pixels copied. CC0 generated assets, seed and hashes recorded.

## System requirements
RW-TEX-01: Dark neutral asphalt with visible aggregate near the aircraft, broad low-contrast age variation, repaired seams and runway-aligned paving lanes. Physical world scales, no stretching aggregate with runway length.
RW-TEX-02: Irregular longitudinal tire streaks concentrated in both touchdown zones with clean shoulders. Runway width/length passed explicitly; wear must not cover nearby roads or grass. Regional paved strips get reduced wear compared with Logan; unpaved strips unchanged. Actual runway use/repair pattern is illustrative, not a surveyed pavement reconstruction.
RW-TEX-03: White strips retain existing geometry and readable contrast, but receive matte, slightly varied paint color. Do not change threshold/lighting geometry or claim new authoritative markings.
RW-TEX-04: Full averaged mips, anisotropic/trilinear sampling, no time-varying noise, fine specular normals, displacement or new coplanar decal stacks. Keep existing mesh density/terrain clearance and draw section count.
RW-TEX-05: Preserve current EV13 lighting, minimap, VSync-only pacing, regional data/elevations, offline policy and joystick calibration/session/preferences.

## Acceptance
Compile game/editor; native regression suite including mip/opaque/parameter contract; cook changed assets into the actual candidate. Inspect actual close ground, cockpit roll and distant runway renders; moving roll capture through150kt is capture integrity, not proof of no shimmer. Run visible desktop moving-flight performance and physical-USB input ownership smoke; compare accepted workload/frame pacing and record failures. Existing nose/HUD/water flicker remains open unless separately demonstrated fixed. No new worn-headset qualification. Promote executable and cooked containers together, with rollback identities; never claim source edits have changed the published package.

## Diagnostic pilot amendment
A physical joystick movement invalidated the first cockpit replay; current hardware then reported strong right-roll outside the safe temporary-center range. Preserve the rejected fixture and original calibration hashes. Add explicit -FlightlineAutomationPilot, gated by BOTH -unattended and -FlightlineLiveFlightBenchmark: neutral primary axes only for graphics/performance replay, no calibration writes. All eight activation-guard combinations tested. Normal launches and separate actual USB/input ownership checks remain unchanged. Compare old/new cooked containers with the same executable and data in the isolated stage; old paint fallback keeps baseline markings present. No hardware neutral or full-deflection claim from the automated pilot.

## Performance assessment policy
The fresh original-material baseline contained one61.70ms warm application stall at12.71s; retain it. An early harness assertion incorrectly required the historical/baseline configuration itself to pass candidate acceptance. Baseline defects are comparison evidence. Candidate gates remain unchanged: zero50ms warm stalls, <=0.5% over33ms, median15.5..18.5ms, either p95<=20/p99<=25 or adequate DXGI samples with <=0.5% held refreshes; before/after median/p95 ratios<=1.05 and p99<=1.10. Assess the already-recorded flights without rerunning to discard the baseline defect. Keep original failing orchestration log and derived assessment report.

## Accepted desktop result
Promoted executable e3e3e210b4c2dfc22f7780128e95b42519789d3d9c812b4b1c8ecbd0ec01b3d7 with all five new cooked containers after40fresh native tests,96moving frames and actual visual review. New material flight: median16.6905ms,p9520.0102ms,p9921.9562ms,max24.0188ms;0warm50ms stalls,0held refreshes across6492consecutive sampled DXGI intervals. Before/after frame ratios1.00183/1.00297/1.00012. Actual USB ownership test1407samples, zero axis ownership error. Published smoke is recorded separately. Original failed importer pin, stale-pack/repack failure, operator-motion failure and baseline-qualified-as-candidate harness failure remain in Saved/Validation for audit. No artificial full-parity, real-airport-survey or universal artifact-free claim.

Published smoke after user confirmed released stick:1,386actual USB samples, all three primary axes0, keyboard ownership error0, calibration/session/settings unchanged and diagnostic pilot absent. Passed. Game closed cleanly after smoke; ready to launch.
