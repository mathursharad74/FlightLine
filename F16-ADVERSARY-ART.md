# Clean F-16 adversary visual model

The enemy uses original geometry built in `Source/Flightline/FlightlineEnemyF16.cpp`. The model is approximately 14.9 m long and 9.8 m across the wings. It represents a clean, single-seat F-16C silhouette with a blended wing root, clipped swept wings, separate stabilators, a swept single fin, bubble canopy, chin intake and single exhaust. There are no missiles, external stores, tanks or pylons. The exterior canopy uses glossy dark blue shading to preserve its silhouette at combat distances; the player's cockpit has separate translucent glazing. The inlet and exhaust have recessed duct geometry. Separate upper, lower, radome and nozzle finishes respond to scene lighting. Fine flaperon, rudder and skin joints follow the modeled surfaces.

| Primary reference | What it informed |
| --- | --- |
| [USAF F-16 fact sheet](https://www.af.mil/About-Us/Fact-Sheets/Display/Article/104505/f-16-fighting-falcon/) | Overall scale, single-seat layout, single engine and unobstructed canopy. |
| [USAF Heritage Flight knife-edge photo, DVIDS 8321255](https://www.dvidshub.net/image/8321255/f-16-viper-demonstration-team-attends-2024-heritage-flight-training-course) | Fuselage silhouette, nose taper, wing root blend, fin and stabilator shape. |
| [USAF Heritage Flight taxi photo, DVIDS 8321269](https://www.dvidshub.net/image/8321269/f-16-viper-demonstration-team-attends-2024-heritage-flight-training-course) | Bubble canopy profile, short chin intake and forward fuselage shape. |
| [USAF inverted display photo, DVIDS 8331776](https://www.dvidshub.net/image/8331776/us-air-force-f-16-viper-demonstration-team-performs-beyond-horizon-air-and-space-show-2024) | Ventral and wing planform cues. |
| [USAF anniversary flight photo](https://www.shaw.af.mil/News/Article-Display/Article/3677010/f-16-viper-demonstration-team-performs-at-the-f-16-first-flight-50th-anniversar/) | Single petaled nozzle and aft body proportions. |

The photos informed the original shape only. None were embedded, reprojected or used as textures. The neutral finish is fictional. The rendering uses two procedural components with a bounded set of material sections, existing project shaders, explicit smooth normals and no collision geometry. This visual asset does not define the AI or ballistic hit volumes. Fine service markings, rivet maps, animated surfaces, landing gear and thermal exhaust effects are outside its current scope.

The cockpit reuses the same clean wing, stabilator, tail and radome geometry for the view through the canopy. Only the forward upper deck is attached ahead of the pilot; the ownship model has no second canopy or enclosing exterior fuselage that could cover the instruments. `Flightline.Combat.F16AdversaryMesh` checks model scale, triangle budget, collision isolation, and per-section geometry, normal and tangent integrity.
