# Measured Massachusetts terrain runtime

`UFlightlineTerrainScenery` consumes the offline imagery index and
`UFlightlineTerrainElevation` numeric DEM. Parent coordinates remain inherited
local east/north meters; Unreal world uses north as X and east as Y, centimeters.

API:

```
SetElevationComponent(UFlightlineTerrainElevation*)
PrimeAt(float east_m, float north_m) // Call before starting the solver process.
bool TryRenderedHeight(float east_m, float north_m, float& height_m)
int32 GetRenderedTileCount()
SetWeatherWetness(float zero_to_one)
```

At most nine neighboring 10 km tiles render. Native 257x257 DEM samples produce
39.0625m grid spacing and at most 1,179,648 triangles for all nine tiles. This is
display grid spacing, not a claim of survey precision, native lidar resolution or
obstacle clearance. The sampler preserves source NAVD88 meters with no invented
ellipsoidal adjustment. A common globally anchored grid avoids differing LOD
edge tessellation; missing/nonfinite data and coverage holes skip triangles.

Real 2023 orthophoto JPEGs and coverage PNGs are read from
`SceneryRuntime/Massachusetts/imagery/index.json`. Images are north up:
U increases west to east; V is one minus north fraction. Bound metadata is checked
against the exact 10km tile. Coverage PNG and municipal coastal masks exclude
missing imagery and opaque white offshore source NoData padding. Inland water can
remain represented by the real imagery and measured surface data. No missing
photograph is synthesized or substituted by an unrelated texture.

Textures are transient BGRA8 with a complete manually generated mip chain.
RGB mip filtering operates in linear color before sRGB encoding; alpha is averaged.
Trilinear filtering and clamp sampling address high-frequency aerial-image shimmer.
Maximum cache is nine terrain meshes and nine textures. Missing terrain retains
the legacy scene rather than pretending all Massachusetts is rendered.

`TryRenderedHeight` returns the barycentric height of the actual displayed triangle.
The numeric DEM loader uses bilinear interpolation; those differ over non-planar
cells. Traffic, vegetation and lights should use the rendered-height callback for
visible contact. Failure leaves the caller's output unchanged; no zero-height
fallback is returned as measured ground. This renderer supplies no collision mesh
or flight-physics altitude correction by itself.

Source actor rebasing is approximate: existing `City_E_N_*` roof and wall batches
share the same measured 600m chunk anchor so separate material actors stay aligned.
Runways, their markings and `AirportProps_*` share one measured airport anchor;
other recognized batches use their bounds center. Their geometry is not
rebuilt per footprint vertex, so this does not establish precise sloped foundations
or runway longitudinal profiles. Legacy aerial actors are hidden only when their
region is confirmed replaced by valid rendered terrain; they are restored when
their streamed replacement becomes unavailable. Existing source actors retain
their original base positions for non-cumulative rebasing.

A flat blue offshore surface is a visual NAVD88-zero approximation. It does not
model tidal variation, waves, bathymetry or local mean-sea differences. This
surface must not be described as measured terrain.

`Flightline.Terrain.RenderedTriangleConsistency` tests analytical triangle height,
continuity on the diagonal, missing-data rejection and Unreal clockwise fronts.
Packaged rendering, coastal gap inspection, shared-edge elevation comparisons,
several regional flights and warmed GPU/memory benchmarks remain required before
claiming a complete visual result. Data-download completion alone is insufficient.
