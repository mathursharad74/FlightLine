---
name: flightline-development
description: Continue, inspect, or rebuild the Flightline Windows Unreal flight simulator, including FlightGear feature parity, Boston-centered Northeast scenery, aircraft systems, cockpit, controls and packaged acceptance. Use for this project, not flight booking or unrelated driving games.
---

# Flightline development

## Current objective and reading budget

The user requested FlightGear feature parity and complete Massachusetts, New York, Vermont, Connecticut, Rhode Island and New Hampshire scenery, with Boston/Logan as the hub. Update specifications/status before code/render work. The requirements baseline is not completed parity.

Default project: `C:/Users/Bose/Documents/Codex/2026-10-06/i-x20/outputs/Flightline-Unreal`. Locate the actual checkout before edits. Read `Docs/FlightGear-Parity/START-HERE.md` and `STATUS.json` first. Query `requirements.json` by domain/ID/status instead of loading all history. Read only the relevant `REQUIREMENTS.md` section, `ARCHITECTURE.md`, `REGION.md`, `VALIDATION.md` or `SOURCES.md` for that slice. These files supersede old Cessna-era summaries. If the checkout is absent, say so; don't fabricate source or reports.

## Preserve the product

The existing game is Unreal5.8.3/C++/D3D12 with compiled JSBSim1.3.1 hosted by portable Python. Current aircraft is an F-16-inspired reconstruction, not an exact production block; earlier170B dynamics/classic172 art are historical. WindowsBuild/Flightline.exe is canonical with its adjacent folders. Do not confuse source compilation, a historical package and actual current launch.

Keep offline local play; solver IPC binds loopback and validates sender/finite data/reset acknowledgment. Camera look must not steer the aircraft. Starts paused with Fly/Pause/Exit visible, free cursor, focus/disconnect pause, M toggle look, I/J/K/L head movement, Q/A zoom, F9 released-stick calibration and explicit throttle pickup. Retain guns-only nearby F-16 encounter, radar contact and zoom, unlocked/locked canopy diamond and world-depth-tested ballistics. Don't port FlightGear keybindings over established user controls.

Before code/art reuse, record exact source/version/license. FlightGear is GPL; public source is not automatic permission for incompatible linking into Unreal. Keep independently specified behavior distinct from imported code/assets and do not claim legal compatibility without review. Reference photos guide original geometry, not unlicensed game textures.

## Work by acceptance evidence

Select a small dependency-ready set of requirement IDs. Record baseline defects and intended observations, implement, compile, run affected regressions, package and inspect actual gameplay. Update IDs only with build/data-specific artifacts. No report/image existence flag substitutes for visual inspection; no synthetic joystick test proves physical deflections. Keep failures and limits. Do not claim all FlightGear facets or every aircraft add-on were analyzed from a source folder list.

World coordinates/datum/coverage must precede six-state scenery expansion; don't stretch the existing Boston flat projection across New York. Preserve holes, source resolution and nodata. Prepare immutable terrain/road/vegetation data off-thread and bound scene commits. Keep existing scenery until replacements are ready.

For art, fix measured proportions/silhouette, fillets, seams and normals first. Inspect front/oblique/side/rear/lean and sun/night poses. Check cooked instanced-material usage and atlas registration. Visual projectiles belong in the depth-tested scene, not a HUD pass over the cockpit. Keep decorative avionics clearly distinguished from functional systems.

Measure moving-play frame times, not stationary FPS or maximum GPU utilization. Rejected runtime render-command-pipe experiments are not shipping optimizations. Source/docs changes after a package don't modify that executable. Run only affected checks again when new failures or changes justify it.

## Compact continuation

Use `Tools/audit_parity.py --domain DOMAIN` or `--status OPEN` for the work queue, and `--release-check` to report unmet requirements without treating missing evidence as success. Keep STATUS.json updated with current package, completed IDs and next dependency. Historical Docs/DevelopmentHandoff references are useful for fragile implementation details, not current acceptance counts. This skill authorizes neither publication nor unrelated process termination, network listeners, paid acquisitions or automatic multi-agent delegation.
