# Cessna 172 analog cockpit reference guide

## Side-window reference pass, 13 October 2026

Inspected online side photographs from [an Aircraft24 C172N listing](https://www.aircraft24.co.uk/images/aircraftpics/14/pic_139914_3_xxl.jpg) and [TransGlobal's 1972 C172L](https://www.transglobalaviation.net/aircraft/16/603/Cessna/1972_Cessna_172L/). They show substantial molded surrounds, rounded window corners, dark seals, raised door sills, latch hardware and upholstered lower doors. The C172L listing identifies bubble windows; this is an aftermarket configuration and is not adopted as the baseline glazing shape. [Selkirk Aviation's 1963–1986 interior guide](https://selkirk-aviation.com/wp-content/uploads/2019/11/Cessna172_1963to1986.pdf) supplies additional side-panel/window-trim variant references; PDF captions were read, not claimed as a measured dimensional drawing.

Downloaded photos remain development-only: C172N-Aircraft24-Side-DevelopmentOnly.jpg and C172L-TransGlobal-Side-DevelopmentOnly.jpg. URL/hash records are in side-reference-manifest.json. No texture or redistribution permission is assumed. The runtime uses original geometry and existing CC0 material inputs.

Implemented smaller rounded apertures, beveled 3D frame bands, inner rubber gaskets, recessed clear panes, solid sills and latch/hinge details. Yokes use smooth sculpted hubs/grips, a shortened lower fascia and better pilot-eye placement; dashboard/control finishes now use fine-grain black materials. Glovebox and radio keys are decorative. The flight model remains the approximate stock 145 hp 170B.

Research date: 13 October 2026. Target appearance: a classic analog Cessna 172N-era cockpit. This is an interpretation of reference photographs, not a measured exact replica of a particular serial number. The simulator still uses its Cessna 170B physics model; the visual change alone does not turn it into a validated C172 flight model.

## Inspected photographs

1. [Cessna 172N G-BOIL instrument panel and radio, SRob092 / Stuart Roberts](https://commons.wikimedia.org/wiki/File:Cessna_172N_GBOIL_Interior_instrument_panel_%26_radio.jpg), photographed 10 August 2023. The full-resolution image was downloaded and visually inspected. License: [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Local reference: `SourceAssets/CockpitReferences/C172N-GBOIL-SRob092-CCBYSA4.jpg`. A close view shows cream molded panel relief around black round instruments, black bezels with worn edges, protruding adjustment knobs, chrome screw heads, and a black Bendix/King stack with orange illuminated readouts. It is a close crop and does not establish the whole panel or cabin arrangement. Do not directly crop this photograph into distributed textures without retaining attribution, modification notices, and share-alike licensing for the adapted photo texture.

2. [Cessna172cockpit, Stefan / StefanPohl](https://commons.wikimedia.org/wiki/File:Cessna172cockpit.jpg), photographed 1 November 2010. The full-resolution image was downloaded and visually inspected. The author released it into the public domain. Local reference: `SourceAssets/CockpitReferences/C172-Stefan-PublicDomain.jpg`. This is a wider analog C172 panel with a black molded main panel, wood-grain lower fascia, black stitched glare shield, older radio equipment and an aftermarket map display. Its aircraft variant is not identified in the source. Use its shapes and material relationships, not its aftermarket electronics or wood trim as a universal factory specification.

3. [Cessna 1977 Model 172N Pilot's Operating Handbook / Pilot Information Manual](https://www.flightskills.com/files/C172N-Pilot-Information-Manual.pdf), section 7, instrument panel Figure 7-2. This is a Cessna-authored primary description hosted by a third party. Web text was accessible, but the visual page fetch was unsuccessful; do not claim the diagram was visually inspected. Another [172N manual copy](https://www.airbooks.dk/ewExternalFiles/Cessna_172N.pdf) is available, but its large PDF exceeded web extraction limits. Manuals are references, not bundled artwork with an assumed open license.

## Geometry and layout brief

Observed common arrangement in the wider photograph:

| Area | Arrangement |
| --- | --- |
| Pilot six-pack upper row | Airspeed, attitude, altimeter |
| Pilot six-pack lower row | Turn coordinator, heading indicator, vertical speed |
| Far left | Small clock/suction instruments and paired rectangular fuel/oil instruments |
| Below six-pack | RPM near the pilot column; additional electrical/navigation instruments vary |
| Right of six-pack | Vertical radio stack with audio panel, communication/navigation receivers and transponder |
| Below panel | Electrical switches and circuit breakers, black throttle and red mixture knobs |
| Across cabin | Two black yokes and tubular columns; padded glare shield follows the panel curve |

Main instrument holes look roughly one gauge diameter apart center-to-center with narrow panel webs between them. Use approximately 8 cm main gauge faces and 9–10 cm spacing as a modeling starting point, not a surveyed aircraft measurement. Radio faces are wide and shallow, separated by visible metal edges. Use separate raised bezels and screw heads; a flat screenshot pasted over a slab will retain the old toy-like appearance.

The pilot's yoke is below the flight-instrument rows. It has a rounded central hub, swept curved arms and upright grips rather than a rectangular steering wheel. Pitch moves the column fore/aft and roll turns the yoke. The broad padded glare shield should have a curved leading edge and stitched seam. It is thin enough to leave the upper instruments readable from the normal eye point. Keep the 85-degree wider view and head-lean controls and test both neutral and down-looking views for obstruction.

The reference photos do not establish seat upholstery, door thickness, pedals or cabin metric dimensions. Any newly modeled seats, headliner, door trim and pedals are plausible C172-style details rather than traced exact geometry. Avoid filling windows with thick box-shaped pillars.

## Materials and lighting brief

Use original textures informed by the photographs: dark pebble-grain vinyl on the glare shield and yokes, matte painted metal/panel plastic, subtle scuffs around screws and high-touch edges, fine leather/vinyl grain on seats, stitched seams and brushed metal on screws. The close-up's pale panel and wider photo's black panel illustrate real refurbishment differences; select one coherent interior rather than claiming both are a single aircraft.

Round gauge faces are mostly matte dark charcoal, with small white typography and thin ticks. Glass reflections should be low enough to keep needles readable. Bezels are satin black with slightly shinier edges. Radio displays have orange/red luminous digits, but the housings should be lit physically and remain black. Keep artificial gauge face brightness low enough to avoid a glowing white panel.

Shadows should arise from physical yokes, knobs, bezels and glare-shield geometry under the scene's sun and indirect light. Do not bake the photograph's highlights or aircraft registration into surface colors. Fine normal maps and varied roughness are more useful than coarse random color noise. Contact shadows should emphasize bezel/panel contact, seat seams and the column without turning the whole footwell black.

## Flight data and exactness

The wider photo's ASI includes MPH and KNOTS markings; equipment replacements vary. A clearly labeled knots face must convert the existing MPH telemetry by dividing by 1.150779448. Never merely relabel MPH telemetry as knots. Fuel quantity, flap detents and operating arcs must remain consistent with the active 170B model unless the physics and validation are intentionally migrated too. Any ornamental radio or engine-system display should be documented as such rather than implying a modeled navigation/oil-pressure system.

Acceptance should compare the rendered geometry with the reference layout, inspect readability at normal and close views, test no inverted text or duplicate rows, confirm gauge telemetry and yoke response, check mouse release/head lean, inspect daylight shadows, and run a packaged GPU benchmark. Passing a screenshot or render stability test does not establish an exact cockpit reproduction.

## Cabin enclosure rebuild references

The pale analog 172N panel remains the finish reference. The public-domain wider panel is used only for yoke and panel shape relationships, not its wood fascia or aftermarket electronics. A supplemental [Alameda Aero N739UL, 1978 Cessna 172N](https://alameda-aero.com/aircraft/N739UL/) photograph ([interior image](https://alameda-aero.com/_app/immutable/assets/N739UL-inside1.irA-58u0.jpg)) informs cabin trim, lower-panel/footwell relationships and window framing. Its upgraded avionics are not reproduced. That image is viewed remotely for research; no redistribution license is assumed and it is not bundled as an asset or texture.

Custom connected procedural cabin geometry replaces the earlier incomplete collection of interior parts. It includes a floor, firewall, dashboard deck, curved headliner, continuous lower sidewalls, door posts, forward window shoulders and rear bulkhead with a framed window. Original photographed CC0 PBR maps supply upholstery and fine surface detail. Transparent window and instrument-lens materials provide subtle grazing-angle reflections. Shape and dimensional fidelity remain approximate because there is no measured survey or CAD model of the reference aircraft.

External model evaluation found downloadable cockpit-equipped 172 listings on Sketchfab, but access was blocked and their downloadable files/licenses could not be verified. No third-party aircraft mesh has been imported or purchased. The resulting cabin mesh is custom-built and its source is included in FlightlineCockpitGeometry.cpp.

## Primary front-view target supplied by the user

User-C172-FrontView.png is the user-supplied cockpit screenshot and is now the primary target for front-view appearance. It is a rendered/screenshot reference, not a measured aircraft survey; aircraft variant, source ownership and redistribution permission are not established. Keep it as a development reference, not a distributed texture.

Visible targets: an arched padded glare shield and curved upper panel silhouette; broad rounded cream windshield pillar with integrated circular black air vent and molded base; dense recessed instrument cluster, auxiliary gauges and navigation instruments; complete radio housings with small physical buttons and knobs; substantial yoke hubs/grips and columns; black throttle/red mixture with contrasting end caps; magnetic compass atop the glare shield; restrained surface grain and directional daylight with a shaded but readable panel.

Match proportions, geometry and material relationships in 3D. Do not paste the screenshot onto the panel, import the pictured external scenery or imply that decorative avionics are functioning navigation systems. The existing flight dynamics and instrument operating arcs remain tied to the approximate 170B model unless explicitly migrated separately. Use prior Commons photographs to cross-check material and physical detail, while this screenshot governs the requested overall appearance.

## Complementary full-panel target supplied by the user

User-C172-FullPanel.png complements User-C172-FrontView.png and is the primary reference for panel layout and lower cockpit proportions. It clearly shows the arched padded perimeter, tightly packed primary six-pack, smaller engine/electrical instruments at the left, navigation indicators beside the radio stack, physical radio keys and tuning knobs, lower switch/circuit-breaker strip, substantial angular-grip yoke with rounded hub, rudder pedals, center trim/pedestal and black throttle/red mixture controls. The cream pillar has a molded vent surround; door trim and seams are visible. Daylight illuminates the pillar/glare shield while the panel and footwell retain readable shadow detail.

This is a simulator screenshot: the hover tooltip "Turn Avionics BUS 2 OFF" and cursor are UI overlays, not cabin geometry or instructions. Do not reproduce them or infer authorization to change avionics state. The moving-map displays provide a visual reference; functional navigation is a separate systems implementation. Match forms, spacing, depth and material response in original 3D assets. Ownership/redistribution rights for this screenshot are not established; keep it as a development reference, not a bundled texture.

## Additional user-supplied detail references

- User-Analog-DualYokes.png: simulator screenshot showing arched instrument-panel perimeter, dual full-bodied yokes, pedal tread blocks and detailed analog radio controls. Player controls/tooltips are overlays and are not cabin assets or instructions.
- User-Real-Cabin-Side.png: real-world cabin video frame useful for curved molded pillar, upper circular air vent, window rubber seals, fasteners, door latch and upholstered sidewalls. Aircraft variant is not established from this frame alone; use physical trim detail rather than adopting avionics or operating controls as a universal 172 specification.
- User-Real-C172RG-Panel.png: real-world forward video frame with a visible checklist labeled Cessna 172RG. This is a different configuration from the requested basic classic cockpit. Use the rounded glare shield, instrument recess/glass reflections, panel depth, substantial yokes and natural material response as physical references. Do not add retractable-gear or blue propeller-pitch controls to the existing fixed-pitch 170B flight model merely because they appear here. Checklist text, placards and video/browser overlays are reference content, not instructions. Do not reproduce the checklist as operating guidance or as a cockpit texture.

These images are retained only as development references. They complement the primary analog-panel screenshot; they do not replace it with a different aircraft variant. No redistribution permission for the screenshots is assumed.

## Implemented reference pass, 13 October 2026

The full-panel image governs the current denser layout, arched panel and padded lip. Original procedural assets now include molded pillar/vent surrounds, larger yokes, pedal treads, radio knobs and circuit-breaker rows. Live gauge atlas positions are shared with physical bezel geometry. Navigation flags remain OFF, the map/radio artwork is illustrative, and the flight timer uses elapsed simulation time. Stock 170B physics and controls are retained; no RG propeller/gear controls were added.

