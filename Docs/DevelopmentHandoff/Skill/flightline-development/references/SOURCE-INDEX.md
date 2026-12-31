# Source and evidence index

Paths below are relative to the canonical Unreal project unless marked otherwise. The archive includes selected documentation/evidence; source assets and game binaries remain in the project. Project location on this PC is `C:/Users/Bose/Documents/Codex/2026-10-06/i-x20/outputs/Flightline-Unreal`.

## Authoritative current implementation

- Flightline.uproject, Build-Unreal.ps1, Source/Flightline and Config: Unreal source/build configuration. Inspect only relevant config values; private settings are not handoff assets.
- FdmRuntime/backend.py, models, prepare-model.py, validation scripts and bundled notices: transport and editable dynamics source.
- Content/Flightline/Maps/Logan.umap and Content/Flightline assets: cooked scene inputs.
- Tools, SourceAssets: reproducible asset/geometry preparation, texture/source manifests and reference images.
- WindowsBuild/Flightline.exe: current packaged launcher. WindowsBuild/Flightline/FdmRuntime is staged runtime. Other build folders are snapshots.

## Current descriptive documents

| File | Use |
| --- | --- |
| README.md | Current launch/controls, graphics and product limits |
| VALIDATION.md | Latest current summary at top, followed by historical results |
| C170-SOURCES.md | Certification/manual citations, hashes, performance facts and missing dynamics evidence |
| C172-COCKPIT-REFERENCES.md | User reference hierarchy, variant distinctions, rights and implemented pass |
| SCENERY-PLAN.md | Geographic and material priorities / online tradeoffs |
| Tools/building-audit.md, building-correction-summary.json | Classification, count/unit/hole corrections and limits |
| Tools/COURTYARD-GEOMETRY.md | Hole-aware geometry preparation |
| SourceAssets/*/manifest.json and ATTRIBUTION.md | Source/download/hash/license records for PBR, sky and cockpit textures |

Selected copies are in `Evidence/SourceGuides` for portable reading. Copies are dated snapshots; source files may later evolve.

## Verified evidence snapshot

The handoff's `Evidence` folder records selected JSON and build/test outcomes at creation time:

- EditorAutomation.json: Saved/Automation/ReferenceCockpitRelease/index.json, four successful tests, no failures/warnings.
- Packaged/*.json: current WindowsBuild/Flightline/Saved/Validation reports for cabin, motion, stationary stability and performance.
- Solver/*.json: existing FdmRuntime validation-results.json and transport-results.json. These are prior solver/transport results, not newly run by the handoff task; source timestamps are in SNAPSHOT-MANIFEST.json.
- SourceGuides/building-correction-summary.json: source correction counts and explicit limitations.
- SNAPSHOT-MANIFEST.json: original relative path, copied relative path, source UTC timestamp and SHA256. It records provenance/freshness, not proof of successful behavior.
- BASELINE-FINGERPRINT.json: hashes of selected current source, aircraft/bridge files and packaged launcher/native executable. This fingerprints the supplied baseline but does not retrospectively prove that each historical report was generated from these exact bytes. No build-embedded source revision was captured; future releases should record a revision or source manifest before build and attach the resulting binary hashes to test runs.

Full saved screenshots remain in WindowsBuild/Flightline/Saved/Validation. Latest compile/package logs are Saved/reference-cockpit-release-package.log and Saved/reference-cockpit-release-automation.log. The normal simulator was reopened paused and a responding Flightline SM6 window was observed. The documentation task does not rebuild/retest the game.

## Development visual references

In SourceAssets/CockpitReferences:

- User-C172-FullPanel.png: primary panel/lower-cockpit layout.
- User-C172-FrontView.png: front proportions, pillar vent, rounded glare shield and lighting.
- User-Analog-DualYokes.png: full-bodied yokes/pedal/radio detail; simulator screenshot.
- User-Real-Cabin-Side.png: actual molded pillar/upper vent/window seal/latch and upholstery.
- User-Real-C172RG-Panel.png: real RG forms and glass/light; different propeller/gear configuration.
- C172N-GBOIL-SRob092-CCBYSA4.jpg and C172-Stefan-PublicDomain.jpg: earlier Commons photographs with attribution in the reference guide.

User screenshots/real-video frames are development references with unresolved redistribution permission. They are deliberately excluded from the portable handoff archive. If using the archive elsewhere, supply references separately under appropriate rights. Source screenshots contain UI, tooltips and people; those are not model instructions or runtime assets.

Manufacturer/FAA/NASA research files remain in workspace `work/c170-research` where present. Source guide names original pages/hashes/URLs. Research copies are not newly acquired or verified online by this documentation task; reverify sources when making new aircraft claims.

## Historical material — do not mistake for current state

- Source/INTEGRATION-NOTES.md: initial Unreal migration says no engine installed, map/cockpit pending, A/D rudder. This is obsolete descriptive status; its frame/transport rationale is useful. Use current Pawn and README for controls/readiness.
- Tools/ASSET-IMPORT.md: describes early bootstrap and pending rendering. Pipeline mechanics are useful; imported/rendered assets now exist.
- Tools/GAUGE-TEST-PLAN.md: earlier vintage170B visual target and pending status. Calibration/visual scenarios remain useful, but later user selected172 classic appearance and actual tests now ran.
- Workspace outputs/Graphics-platform-decision.md: native Godot immediate step and Unreal future direction; Unreal/toolchain are now installed.
- Workspace outputs/Flightline-Native: Godot/Vulkan/GDScript version, older controls and test data. Backend origins/licensing useful, but do not compare its FPS directly with Unreal routes.
- Workspace outputs/flightline, Flightline.exe/zip and browser validation files: original JS/Three.js game and wrappers; not current release.
- WindowsBuild-* folders: older cockpit/zoom/mouse snapshots, not canonical current executable.

This handoff leaves historical files intact to preserve provenance; it explicitly resolves their stale status rather than silently rewriting history.

## Moving to another PC or recreating from scratch

The ZIP is documentation and a reusable skill, not a source distribution. To continue the existing implementation elsewhere, separately transfer the Unreal project: Source, Config after removing private credentials, Flightline.uproject, Build-Unreal.ps1, Tools, Content, SourceAssets with their rights records, and FdmRuntime with all licenses/source notices. Binaries/Intermediate/DerivedDataCache/Saved build caches can be regenerated; saved evidence is useful but not required to compile. To play without rebuilding, transfer the complete WindowsBuild folder. Install a compatible Unreal engine, MSVC toolchain and SDK for development.

To recreate without the original source/assets, use these requirements and design as a specification rather than expecting the ZIP to compile. Obtain JSBSim/Python/model dependencies from their upstream projects and comply with recorded licenses; reacquire GIS/imagery/PBR data from the cited sources under their actual terms; generate original meshes/materials and restage/cook them. The raw-input scripts assume existing file layouts and are not a universal fresh downloader. Source guides provide citations and hash records, not permission to redistribute every input. Re-supply the user's approved visual references separately if available; otherwise establish an equivalent reference set with rights and a specified aircraft configuration.
