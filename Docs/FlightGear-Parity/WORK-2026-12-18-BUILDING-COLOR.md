# Building color —18December2026

User requests more color in skyscrapers, buildings and houses. Existing regional source has only per-ID gray0.82..1.0 tint and uses the same tint on walls/roofs. Add deterministic material- and height-aware facade palettes (brick, pale masonry, muted residential siding, blue/green/bronze glass), independently varied charcoal/slate/brown/terracotta roofs. Stable building-ID hashing must preserve appearance across tile/LOD transitions; no frame animation, new material variants, meshes, texture loads, lights or draw calls. Preserve source footprints/heights, density budgets, offline operation, water/runway appearance and all aircraft/joystick/VR behavior. Palettes are plausible artistic materials, not surveyed per-address colors. Roof/facade contrast should remain visible from the air without neon/emissive surfaces.

Validate actual Boston skyline and a residential town before/after in packaged captures, native city/data regressions, and matched moving Boston performance. Preserve baseline/rollback, calibration and current G/F controls. A color-only build does not imply new VR headset or full scenery accuracy certification.

Implementation contract: encode color multipliers divided by3 into linear8-bit vertex/custom channels, quantize both paths identically, and multiply by3 in the four shared city material graphs. This avoids procedural vertex clamping and preserves the intended brighter palette across all render paths. Publish executable and freshly cooked containers together; unchanged water/runway material source is retained but container hashes necessarily change.

Native first-run evidence is retained in `Native-FirstRun`: the new exact-repeat assertion used `FLinearColor::Equals` with zero tolerance (strict comparison rejects even equality). Corrected the fixture to exact equality; final complete42-test run passes. No runtime palette algorithm changed for this assertion correction.

## Completion

Published `ae626d31f51a04cee3df4ac27a47254352a870040e9f87617a9c717951ec4aef` with matching freshly cooked materials after42native checks and actual Boston/Lexington before/after view inspection. Matched120second flight remains16.670ms median/~60FPS; GPU p95ratio1.00058. Wall p95/p99ratio1.07177/1.09144, zero warm33.33ms frames/50ms stalls,5,838consecutive DXGI intervals with zero held refreshes. Startup/loading retained in reports and excluded from warm metrics. No physical VR qualification. See release, visual review, automated results and rollback in the corresponding BuildingColor-20261218 folders.
