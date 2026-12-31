# Flightline development handoff

**Aircraft update (November 2026):** The user explicitly requested the fighter migration and a dogfight game. The current game instantiates the photo-referenced F-16C-inspired cockpit and the pinned JSBSim F-16 model with documented local corrections. See [DOGFIGHT.md](../../DOGFIGHT.md), [F16-DYNAMICS.md](../../F16-DYNAMICS.md) and [VALIDATION.md](../../VALIDATION.md). The civilian baseline below is historical; its aircraft fidelity and controls evidence does not certify the new jet.

Baseline: 13 October 2026. This package reconstructs the requirements, implemented design, decisions and remaining plan from the user's requests, current source and saved evidence. It is a retrospective engineering handoff, not a claim that every design choice was specified before implementation. Future milestones below are proposals, not completed work.

Read [CURRENT-STATE.md](CURRENT-STATE.md) first for the subsequent sculpted-yoke and closed side-window refinement. It supersedes the older baseline details and reports 29 current render captures. Evidence snapshots below preserve the earlier baseline.

## Read in this order

1. [Requirements and acceptance criteria](REQUIREMENTS.md): user intent, priorities, status and measurable acceptance.
2. [Architecture and implementation design](ARCHITECTURE.md): component ownership, coordinate/transport contracts, cockpit construction and asset pipeline.
3. [Decisions and development history](DECISIONS.md): platform evolution, rationale and failures that must not recur.
4. [Remaining implementation plan](PLAN.md): ordered milestones, dependencies and exit criteria.
5. [Build and validation runbook](VALIDATION-RUNBOOK.md): commands, evidence and limits.
6. [Source and evidence index](SOURCE-INDEX.md): exact files, snapshots and stale-document warnings.
7. [Continuation prompt](CONTINUATION-PROMPT.md): paste into the model taking over.

## Current product

Flightline is a local Windows Unreal 5.8.3 C++ prototype using DirectX 12, SM6, Lumen, virtual shadow maps, Nanite city assets and TSR. Boston/Logan scenery comes from local aerial imagery, building outlines and approximate airport geometry. A portable Python process hosts the compiled JSBSim 1.3.1 C++ solver; the game and solver exchange JSON over loopback UDP. Python is a bridge, not the aerodynamic integrator.

The selected flight target is a stock 1955 Cessna 170B, 145 hp, fixed-pitch propeller. Its aerodynamic model is derived from a C172 proxy and calibrated to selected published 170B performance points. Later user requests selected a classic C172-looking cockpit using supplied screenshots and photographs. That appearance change did not migrate the flight model to a C172. Do not silently merge those two aircraft configurations.

Canonical source folder on this PC:

`C:/Users/Bose/Documents/Codex/2026-10-06/i-x20/outputs/Flightline-Unreal`

Current executable: `WindowsBuild/Flightline.exe` inside that folder. Preserve adjacent `Engine` and `Flightline` directories. Other WindowsBuild-* folders and the Three.js/Godot executables are historical snapshots.

## Verified baseline and remaining limits

- Windows Development packaging succeeded; latest evidence is `Saved/reference-cockpit-release-package.log`.
- Four editor automation tests passed with zero failures/warnings: `Saved/Automation/ReferenceCockpitRelease/index.json`.
- Four packaged diagnostic runs exited normally and saved 27 images: twelve cabin views, six motion samples, six cockpit/stability views and three route captures.
- On RTX 5060 Laptop, D3D12, 1920x1080 Epic quality, median frame times were 14.10 ms Logan, 15.28 ms Harbor and 16.31 ms Downtown: about 61–71 FPS. These short paused-aircraft benchmarks do not establish sustained flight performance.
- Classic cockpit improvements include the arched panel, padded glare shield, molded vents, larger yokes, pedal treads, aligned 4K gauge atlas, physical knobs and visible placards.
- Scenery is still flat, repetitive and incomplete; cockpit shapes remain approximate; small seam highlights and temporal changes remain possible. Radios/GPS and compass housing are decorative. NAV indicators show OFF. Turn indication is an approximate bank cue.
- No evidence establishes exact C170B handling, certified training suitability, fully functional avionics, MSFS2024 visual parity or zero artifacts in every condition.

## Using the skill

The reusable skill is `flightline-development`. Its entrypoint is the sibling `Skill/flightline-development/SKILL.md`; a discoverable copy is installed under `C:/Users/Bose/.codex/skills/flightline-development`.

Use `$flightline-development` with the continuation prompt. The skill preserves aircraft configuration, controls, geometry/transport invariants and evidence requirements. It does not select or switch your AI model. Choose the model in the app, then provide the prompt and project folder. A model that does not support Codex skills can read SKILL.md and this handoff directly.

The handoff contains no copied commercial/manual image textures. Supplied cockpit references remain in the project's SourceAssets/CockpitReferences directory for development inspection. The portable handoff archive contains documentation, the skill and selected JSON evidence; it is not the multi-gigabyte source/game distribution.
