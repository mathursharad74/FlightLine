# High-peak snow

User requests snow on appropriate higher peaks. Original artistic late-autumn/winter summit cover, not permanent glaciation or live measured snow depth. Blend in above roughly1.0-1.2km (latitude-dependent), becoming fuller400m higher. Native-grid slope controls accumulation; steep rock retains patchy/bare surfaces. Lowlands, water and airport/runway materials remain unchanged. Source elevations, shape, collider/flight heights stay untouched.

Implement vertex-alpha accumulation on terrain worker, low-frequency world-space mipmapped variation and matte snow color in regional terrain master. Avoid fine bump/specular/animated snow noise and extra geometry/stream resources. Keep sea masks, imagery, weather, warm proxy publication, gate route, unlimited fuel, joystick/VR controls.

Acceptance: finite bounded coverage and altitude/latitude/slope/water limits; actual cooked White Mountains, Mansfield and Marcy images; normal Boston/mountain moving-flight frame times. Preserve all saved preferences and rollback. Physical headset review and measured snow/seasonal model are not implied. WORLD-09 seasonal visuals remain partial.

Promoted after32native tests/0warnings, three cooked summit views visually inspected and two actual solver flights. Timings:{"Washington": {"distance_m": 10214.469073716382, "wall_frame": {"samples": 2868, "median_ms": 17.32960343360901, "p95_ms": 20.56889981031418, "p99_ms": 30.492600053548813, "max_ms": 32.22170099616051, "over_100ms": 0, "over_250ms": 0}, "hitches_over_50ms": []}, "Boston": {"distance_m": 9915.4979289031, "wall_frame": {"samples": 2339, "median_ms": 21.3438980281353, "p95_ms": 24.162501096725464, "p99_ms": 33.74980017542839, "max_ms": 38.427501916885376, "over_100ms": 0, "over_250ms": 0}, "hitches_over_50ms": []}}
Saved settings restored byte-for-byte; rollback retained. Release binary/material/image hashes in release.json. Physical headset review remains unperformed.
