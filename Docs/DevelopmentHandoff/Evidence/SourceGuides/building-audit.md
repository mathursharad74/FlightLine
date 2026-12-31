# Boston and Logan building audit — 2026-10-13

The excessive density has identifiable import causes. The source is municipal building **parts**, not one record per separate building, and the legacy converter turns courtyard holes and several non-building categories into solid blocks. Heights are generally converted from feet correctly; a global height-unit error is not supported by the data.

## Provenance and reproduction

- Raw: `work/realism/buildings.json`, 16,098 City of Boston GIS features, all OBJECTIDs unique. Pagination duplication is absent.
- Acquisition: `work/realism/download.cjs` and `complete-buildings.cjs`, City Assessing DOIT.buildings MapServer layer 2, query envelope -71.087,42.342,-70.985,42.379, WGS84 output, all fields.
- Legacy conversion: `work/realism/prepare.cjs`, then `outputs/Flightline-Unreal/SourceAssets/buildings.json` (16,353 rings). Unreal generator extrudes every entry from ground zero.
- [Official live layer metadata](https://gis.boston.gov/arcgis/rest/services/Assessing/DOIT_buildings/MapServer/2?f=pjson), checked 2026-10-13, defines ELEVATION_GROUND_LEVEL as roofline above ground and height units as US survey foot; its IEL_TYPE domain includes buildings, outbuildings, mobile trailers, foundations, ruins and overhead walkways. Dataset metadata warns that currency and completeness are not guaranteed.

## Quantitative findings

| Finding | Count | Consequence |
|---|---:|---|
| Source features / distinct BUILDING_ID values | 16,098 / 11,029 | Many parts represent one real building; feature count cannot be described as separate buildings. |
| Source exterior rings / interior rings | 16,098 / 333 | Converter loses hole semantics. |
| Interior rings retained in active converted JSON | 316 | Rendered as courtyard-filling buildings; outer roof also covers hole, requiring actual hole triangulation. |
| Rings rejected by legacy 150-vertex limit | 78 | Detailed real outlines can be omitted. |
| Repeated converted IDs | 304 surplus occurrences | Primarily multipart/hole processing, not duplicated download pages. |
| Identical rounded point sets | 207 surplus occurrences | Geometry overlaps exist; do not blindly delete by building ID or by outer ring alone, because courtyard boundaries can match adjacent parts and roof levels differ. |
| Raw identical ring point sets | 39 surplus occurrences | Some boundary reuse already in source. |
| All-source category counts | BLDG 15,187; OUTBLDG 645; MOBILE 139; OVHD-WALKWAY 104; RUIN 10; CONSTRUCT 9; FOUNDATION 4 | Legacy imports every category as a solid building. Elevated walkways extend down to ground. |
| Height selection | 15,971 primary roof-above-ground; 53 2010-height fallback; 74 25ft fallback | Most heights are measured, not randomly assigned. |
| Records clamped to minimum 3m | 653 | Short structures gain artificial height. Five negative primary heights incorrectly bypass a valid positive fallback because JavaScript truthiness accepts negatives. |

Regional diagnostic rectangles use mean of first-ring vertices; these are **not official airport boundaries or counts of distinct buildings**:

| Region | Envelope | Feature parts and categories | Median converted height |
|---|---|---|---:|
| Broad Logan area | lon -71.025..-70.985, lat42.350..42.379 | 389:289BLDG,41MOBILE,24OUTBLDG,34OVHD-WALKWAY,1CONSTRUCT | 10.41m |
| Downtown core | lon -71.065..-71.045, lat42.350..42.365 | 2,061:1,988BLDG,49OUTBLDG,15OVHD-WALKWAY,9MOBILE | 22.94m |

The Logan box extends into nearby East Boston and includes legitimate hangars, support facilities and multipart terminals. It does not establish that 389 separate buildings exist inside Logan. A precise comparison needs a Massport airport perimeter and imagery overlay. Downtown's visual crowding is also amplified by repeated generic facades, all parts extruded to the floor, filled courtyards, absence of stepped roof detail, and an incorrect flat terrain base. These are verified representation limitations, not proof that all municipal footprints are erroneous.

## Isolated corrected source

`Tools/correct_building_source.py` creates **only** `SourceAssets/buildings-corrected.json` and its correction summary; it does not replace the active source or meshes.

- Schema: existing `id`, `height`, `points` retained; `holes` contains interior rings. Additional category, building/part ID and height-source provenance retained.
- Output: 15,832 exterior polygons /333 holes, only BLDG and OUTBLDG.
- Excludes 266 records in inappropriate categories pending category-specific elevated/temporary geometry.
- Restores detailed rings above the legacy vertex cap and accepts only positive measured heights before fallback.
- Stores local coordinates to 0.001m rather than legacy 0.1m: coarse rounding caused small courtyard topology/roof-area mismatches. This is numeric storage precision, not a claim of millimeter survey accuracy. No outline or hole is removed to repair the issue.
- Complete compound geometry (outer plus holes) has zero exact rounded duplicates; avoids removing valid adjacent parts by matching an outer ring alone.
- Does not remove airports by a broad rectangle, claim current imagery reconciliation, or synthesize terminal shapes.

Next: hole-aware triangulation, imagery alignment at exact airport perimeter, separate elevated connectors and trailers, real terrain base elevations, stepped multipart rooftops, then a before/after overhead and pilot-view comparison. Preserve airport support buildings that agree with imagery rather than randomly reducing density.
