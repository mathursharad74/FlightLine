# Regional terrain color

Massachusetts retains existing MassGIS2023 spring aerial photographs where available. Other active-region terrain uses NASA Earth Observatory Blue Marble: Next Generation, served by NASA GIBS/ESDIS: historical2004 MODIS true-color imagery, nominal500m. This is broad geographical color, not contemporary high-resolution ground photography or dynamic seasons.

The offline preparation step samples the provider's unshaded CRS84 imagery into32pixel/.125degree tiles. Source metadata, exact source URLs, hashes and output hashes accompany `SceneryRuntime/TerrainColor/index.json`. Original mapped street darkness is retained over satellite color; generated green/gray land palette is replaced. This compositor never alters MassGIS photographs. Existing independently mapped shoreline masks, measured elevations and separate summit snow remain.

Prepare: `python Tools/scenery.py terrain-color --profile SceneryProfiles/northeast-great-lakes.json`. This explicit asset-preparation command downloads source tiles and caches them. Gameplay does not download imagery.

Offline audit: `python Tools/scenery.py terrain-color-audit`. Geographic reference: `python Tools/verify_terrain_color_geography.py`. Packaged tests: `python Tools/validate_terrain_color.py --label DetailPreserved`. These preserve joystick calibration and compare moving flight, not just stationary FPS. Actual captures require inspection before promotion.

Credits: NASA Earth Observatory; NASA Global Imagery Browse Services, part of ESDIS. [Dataset description](https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/). MassGIS and Overture credits remain in CREDITS.txt. The mapped street overlay remains an ODbL-derived data layer, separate from NASA source imagery.

Known limits: coarse historical colors cannot supply fine road/building/field imagery; different acquisition seasons can be visible at photography boundaries. Existing schematic geometry, shoreline/drainage artifacts and bright/hazy lighting remain. User-reported nose/HUD/shadow flicker is a separate open investigation. Desktop testing does not qualify current-build Quest comfort/performance.
