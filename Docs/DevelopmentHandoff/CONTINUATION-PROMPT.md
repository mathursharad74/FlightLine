# Prompt for the next model

Copy the block below into the model taking over. If moving computers, adjust the project and skill paths and the requested milestone. This is model-independent; no model switch is performed by this file. The archive's portable skill is Skill/flightline-development/SKILL.md. You may copy that entire folder to your Codex skills directory, or give the model its extracted path directly.

```text
Use $flightline-development to continue my Windows Flightline simulator.

Project: C:/Users/Bose/Documents/Codex/2026-10-06/i-x20/outputs/Flightline-Unreal
Handoff: Docs/DevelopmentHandoff/START-HERE.md
Skill: C:/Users/Bose/.codex/skills/flightline-development/SKILL.md

Read the handoff requirements, architecture, decisions, remaining plan and
validation runbook. Inspect the current implementation and latest evidence
before changing code. Historical JS/Godot builds and early Unreal notes are
not the current release. WindowsBuild/Flightline.exe is canonical.

My priorities are a very realistic, smooth classic Cessna cockpit without
unintended gaps, angular silhouettes or flashing; geographically accurate
Boston and Logan scenery; realistic flight characteristics; and a usable
Windows application that uses the RTX 5060 Laptop GPU well. Unreal is already
installed and migration is implemented. Improve this project rather than
starting another browser prototype or building a new graphics engine.

The flight target I selected is stock Cessna 170B, 145 hp, fixed-pitch. I later
selected classic C172-looking cockpit references. The current hybrid is an
explicit approximation, not exact 170B handling or a fully modeled C172.
Preserve those choices unless we deliberately decide to migrate both physics
and visuals to a coherent new aircraft configuration. Do not invent measured
derivatives, functional avionics, magnetic heading or MSFS2024 parity.

Preserve Q zoom in, A zoom out, Z/X rudder, free mouse by default, RMB look
only while held, Esc release/pause, visible Exit and paused startup. Looking
must never change aircraft physics. Keep the game offline; current solver
IPC is loopback only. Preserve transport reset/units/signs and source licenses.

Use the supplied reference guide and images in SourceAssets/CockpitReferences.
Build original geometry/art or properly licensed assets; don't bake screenshots
or copy UI overlays into the panel. Read the mesh winding, UV/tangent, atlas
registration and material-cache lessons before touching cockpit geometry.

For each implementation loop, explain the concrete defect and intended result,
finish the change, build and run appropriate tests, inspect actual packaged
renders, fix observed mistakes, and record evidence and remaining limitations.
All four automation test identities are required when running the engine suite;
NullRHI passes alone do not prove visual quality. Short paused scene benchmarks
do not prove sustained live-flight performance. Use agents if I authorize them
or applicable instructions permit it; keep file ownership explicit.

Inspect M0 baseline evidence first; rerun only if source, package or environment
changed or existing evidence is insufficient. Then start M1 in PLAN.md: improve
cockpit proportions and authored detail against
the primary full-panel reference. Give me a concise plan and your observed
remaining defects first, then continue with the agreed implementation scope.
Do not ask me to repeat the already documented requirements.
```

For a model without skill support, replace the opening sentence with: “Read SKILL.md at the supplied path and use it as the development workflow,” then provide the project and handoff files. The portable archive includes a skill copy under Skill/flightline-development.
