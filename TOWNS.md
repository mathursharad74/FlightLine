# Towns and rural buildings

F3 opens the town/city selector. Search by name and state/province code, for example MA Lexington or VT Woodstock. Choose the matching location, select Prepare town/city flight, then press P to fly. Same-name settlements show coordinates to distinguish them. Empty search restores the full list; no matches clears the destination. The flight stays paused after travel.

The expanded catalogue includes16,095 GeoNames populated-settlement entries without a population cutoff across MA,NY,VT,CT,RI,NH and Quebec. It includes neighborhoods, hamlets and villages, not16,095 municipalities. Mapped building queries cover the entire requested administrative region, including scattered houses and farms between named centers. Buildings retain mapped footprints/courtyards; heights use source-provided values or explicit class/floor estimates. Footprint fragments under12m2 and underground structures are excluded. Open source maps can omit real buildings or contain imperfect detections; no invented grids are substituted for unmapped places.

Original generic textured facades and flat/gable/hip roofs are used. This is not photogrammetry or exact architecture of every property. Existing Boston detail, MA aerial imagery, roads, airport lighting, snow, route gates, unlimited fuel and controls are retained. Additional ground imagery is original mapped cartography. Existing detailed coast imagery is retained; new water raster preparation uses at most2.3m angular simplification below the new raster pixel size, with raw source retained.

Measured USGS NAVD88 ground is retained. Canadian CDEM CGVD28 ground now follows mapped buildings and approach buffers throughout Quebec, including remote settlements. This does not fill the entire uninhabited province with high-resolution terrain; vertical-datum harmonization remains open. Buildings stream by distance and size; small houses disappear sooner than skyline towers to keep memory and scene work bounded. New generic buildings have no collision or per-building lights.

The runtime is offline. Source/license manifests and an export helper are in SceneryRuntime/RegionalCities. Detailed release identity, counts, validation and any source-coverage exceptions are in TOWNS-RELEASE.json. Current-build headset acceptance is separate from desktop tests.

A small number of placements touching coarse-grid voids use measured original raster pixels or explicitly flagged, bounded nearby-measurement estimates; primary DEM nodata is preserved. Two OSM structures on isolated offshore rocks,over34km from a catalogued settlement, remain excluded because reliable ground was unavailable. See coverage-exceptions.json. Town markers are source-catalogue coordinates and may represent a wider municipality rather than its downtown.

The regional coordinate guard extends to3,000km to support Quebec’s far north. Six quick-travel destinations use documented inhabited-village starts instead of administrative territory centers, while retaining raw catalogue coordinates. Catalogue entries without nearby mapped structures show limited map detail in the selector.


Current runtime adds automatic density within a measured frame-time budget. See DENSITY.md and DENSITY-RELEASE.json for the current executable identity and performance; TOWNS-RELEASE.json is the preceding data-release baseline.
