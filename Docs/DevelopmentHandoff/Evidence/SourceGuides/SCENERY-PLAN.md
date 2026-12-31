# Scenery improvement priorities

13 October 2026.

1. Correct geography before adding detail. Municipal rings include courtyard holes and non-building structures; the old preparation treated each as a building. Remove exact redundant entries, preserve courtyard voids, classify overhead walkways separately, exclude mobile objects, and compare Logan footprints against contemporary aerial imagery and Massport maps. Do not thin real downtown buildings arbitrarily.
2. Match real skyline silhouettes and Logan terminals, garages, hangars and control tower. Give airport structures their proper heights, roofs, materials and jet bridges rather than office-building facades. Date reference imagery and document construction changes.
3. Replace repeated procedural facades with photographed PBR material sets: base color, roughness, normal and appropriate metallic/opacity. Use correct metre-scale window spacing, varied roof/weathering decals and realistic glass. Reserve 4K textures for close structures; use texture streaming and atlases to fit the 8 GB GPU.
4. Add real terrain elevations, coastlines/water, roads, trees and airport surface markings. Remove baked imagery shadows where possible and avoid photographic roofs conflicting with independent shadows.
5. Closest visual shortcut: licensed city photogrammetry plus custom airport meshes, using Cesium for Unreal where compatible. Google Photorealistic 3D Tiles requires service credentials, attribution and permitted usage; this adds online access and is not automatically an offline redistributable package. Prefer licensed local data if offline operation remains required.
6. Retest fixed Logan/Harbor/Downtown routes and cockpit views. Compare top-down overlays with source imagery, instrument readability and GPU frame times. Maintain a documented texture/VRAM budget and inspect temporal shimmer before increasing resolution.

Primary references:
- City of Boston building layer: https://gis.boston.gov/arcgis/rest/services/Assessing/DOIT_buildings/MapServer/2
- MassGIS building structures: https://www.mass.gov/info-details/massgis-data-building-structures-2-d
- Massport interactive airport map: https://maps.massport.com/
- Cesium Unreal photorealistic tiles: https://cesium.com/learn/unreal/unreal-photorealistic-3d-tiles/
- Microsoft scenery generation/materials: https://docs.flightsimulator.com/html/Introduction/Using_The_SDK.htm

The renderer already supports realistic lighting. Higher texture resolution alone cannot correct wrong geometry or reproduce an entire commercial simulator's asset library.
