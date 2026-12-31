# Nationwide scenery and visible relief

**DEFERRED BY USER — 16 December 2026:** return to MA, NY, VT, CT, RI, NH, MI, Ontario and Quebec. This national specification is retained as future scope only. Do not start national acquisition or apply its storage admission budget to the existing regional workflow.

## Canada scope amendment

The active combined profile is `SceneryProfiles/united-states-canada.json`: all 50 US states plus DC, and all 10 Canadian provinces and three territories (AB, BC, MB, NB, NL, NS, NT, NU, ON, PE, QC, SK, YT). This includes Newfoundland, Labrador and Arctic islands; administrative polygons, not a mainland bounding box, determine coverage. Boston remains the hub. The USA-only profile is retained for independent use.

- CANADA-01: inventory all 13 administrative units, settlements, mapped buildings, roads, shorelines and open aviation facilities. Missing northern data stays an explicit omission; source coverage is not a guarantee of every real structure.
- CANADA-02: select elevation by actual coverage, source resolution, license and datum. Audit Arctic islands, coastlines and northern nodata independently. Do not assume the existing Ontario/Quebec acquisition path covers the entire country or that one source resolution applies everywhere.
- CANADA-03: integrate Canadian horizontal/vertical source datums and geoid transformations into the shared ECEF/local-sector runtime; distinguish CGVD28, CGVD2013 and ellipsoid heights. Validate seams across provincial and international boundaries, lakes and coastlines.
- CANADA-04: preserve measured relief and ridge heights. Inspect the Rockies, Coast Mountains, Mount Logan, Laurentians, Shield, Baffin and Ellesmere relief at flight altitude, with stable rock/snow materials and distance LOD. Hills must retain terrain shape and lighting, not only a raised green surface.
- CANADA-05: airport surfaces and physical lights follow source records; the separate long-distance airport locator remains an aid. Keep offline runtime, joystick and Quest compatibility; bound streaming memory and scene commits.
- CANADA-06: replace the inherited USA 600GiB provisional lower-bound estimate with a combined source/tile/cache/build inventory before acquisition. Current C: capacity is insufficient even for that lower bound. No national bulk data has been generated and no combined national package has passed acceptance.

Scope amendment: all50 states plus WashingtonDC; retain Ontario/Quebec and Boston hub. Preserve offline gameplay and existing controls/Quest/joystick. Explicit build-time downloads remain separate from game/editor networking. No bulk download until storage preflight succeeds; no new Unreal launch until pending offline network policy is resolved.

Known blockers: C: has approximately97GiB free, insufficient for national sources, terrain, buildings and multiple build copies. Provisional generation budget600GiB plus40GiB reserve; replace this estimate with source/coverage counts before acquisition. Current Boston AEQD renderer/inverse is limited to3000km and cannot correctly represent Hawaii/Alaska. Its3000m elevation validity ceiling would discard western/Alaskan summits. Extending that flat chart is forbidden as a substitute for a national coordinate system.

System requirements:
- NATION-01: exactly50 states+DC inventoried; Alaska Aleutians partitioned per polygon/dateline, never a359degree query. Canada scope preserved separately. Coverage/source omissions explicit.
- NATION-02: geodetic tile storage and WGS84 ECEF with local tangent mesh frames, double precision and origin management. Orthometric DEM heights convert to ellipsoidal heights through explicit geoid metadata; never silently treat NAVD88/CGVD28 as ellipsoid height. Aircraft, camera, water, roads, buildings, airports, labels and ballistics must share the frame before nationwide activation.
- NATION-03: USGS terrain source availability selected per region. Alaska2arcsecond/IfSAR and available higher-resolution sources are identified honestly; resampling never claims increased source detail. Native terrain validity supports-450..9000m, source nodata retained.
- NATION-04: stream only nearby sectors; compressed data/source provenance and cache policies require measured storage planning. Full downloads are resumable and bounded. Preserve current package/rollback/preferences.
- RELIEF-01: physical terrain heights remain1:1; no automatic exaggeration, airport flattening or fabricated peaks.
- RELIEF-02: native-grid normals include correct one-sided derivatives at tile borders; no upward-normal border bands that flatten slope lighting.
- RELIEF-03: imagery does not overwrite all rocky-slope cues. Blend stable mipmapped rock/macro textures by slope and altitude, preserve water/road/airport masks and snow. No animated glitter, sharp high-frequency normal maps or world displacement that reintroduces shimmer.
- RELIEF-04: ridge/peak LOD errors are bounded and tested at cockpit heights, with actual source reference elevations. Inspect Washington/Marcy, Appalachians, Rockies, Sierra/Cascades, Denali and Hawaiian volcanic relief in daylight low/high sun and distance views; neither screenshot existence nor a flat colored DEM certifies visual quality.
- RELIEF-05: paired moving-flight desktop and worn-headset performance/temporal checks before release. Baseline stalls and unresolved offline approval are retained, not erased.

Delivery: preflight/profile/specification; globe-coordinate/math foundation; improve existing terrain normals/material recipe and height guards; national region/source planning; integrate sector streaming/geoid handling; acquire in bounded batches only after storage is supplied; bake/stage/verify/render/flight-test; promote with rollback. Current nationwide coverage is NOT generated or playable.
