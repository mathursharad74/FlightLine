# Reference ledger

Accessed 22 November 2026 through web tools. These links are research provenance; remote content is not bundled code/art. A source reference on a requirement means category evidence, not that its numeric threshold came from FlightGear.

| Key | Primary source | Reviewed scope / limits |
|---|---|---|
| FG-M | https://flightgear.gitlab.io/getstart/release-2024.1/en/HTML/getstart-en.html | Versioned 2024.1.7 manual contents; not every chapter or runtime behavior |
| FG-U | https://flightgear.gitlab.io/getstart/release-2024.1/en/HTML/getstart-ench5.html | Menus, controls, cockpit interaction and generic autopilot. Flightline keeps its existing key bindings |
| FG-F | https://flightgear.gitlab.io/getstart/release-2024.1/en/HTML/getstart-ench6.html | Feature categories including playback, external displays and refueling; detailed implementation still to inspect |
| FG-I | https://flightgear.gitlab.io/getstart/release-2024.1/en/HTML/getstart-ench10.html | IFR workflow reference; airport/nav cycles require separate current sources |
| FG-A | https://raw.githubusercontent.com/FlightGear/flightgear/next/src/CMakeLists.txt | Source subsystem manifest inspected; evolving branch, commit not pinned |
| FG-G | https://raw.githubusercontent.com/FlightGear/flightgear/next/src/Instrumentation/CMakeLists.txt | Instrument families listed in source; no full behavioral inspection |
| FG-R | https://github.com/FlightGear/flightgear | Official mirror and GPL statement; clone/full commit audit pending |
| FG-W | https://www.flightgear.org/about/features/ | Top-level product categories; not an exhaustive specification |
| DEM | https://www.usgs.gov/3d-elevation-program | Elevation source candidate. Product resolution, availability and vertical datum must be checked per tile |
| FAA | https://www.faa.gov/air_traffic/flight_info/aeronav/aero_data/ | Airport/nav/airspace data entry point. Record cycle and individual product terms |
| BND | https://www.census.gov/geographies/mapping-files/time-series/geo/carto-boundary-file.html | State boundary source candidate. Generalized boundaries are not surveyed airport geometry |
| LOCAL | Flightline source, README, F16-DYNAMICS.md, Docs/MASSACHUSETTS-EXPANSION.md | Existing functionality and known limits; old reports must not count as fresh acceptance |

FlightGear wiki Property_Tree/Autopilot pages returned access errors in this pass. A release-branch source URL also failed. No content from those failed requests is treated as verified. Source categories include aircraft, airports, ATC, canvas, radios, autopilot, environment, UI, input, instruments, models, multiplayer, AI, navaids, network, scenery, scripting, sound, systems, time, traffic and FDM.

Next research evidence: resolve an immutable stable source revision and compatible data snapshot; save hashes/licenses for inspected files; run reference scenarios in a separately installed FlightGear; record aircraft version and services; compare input/output traces and screenshots. Reference behavior changes with selected aircraft and add-ons, so record those explicitly. Never describe the bare engine's capabilities as a guarantee that every aircraft implements them.

## Quest 3S USB Link references — reviewed 13 December 2026

| Key | Primary source | Reviewed scope / limits |
|---|---|---|
| META-LINK | https://developers.meta.com/vr/documentation/unreal/unreal-link/ ; https://www.meta.com/help/quest/140991407990979/ | Official Quest 3S Link support, active Meta OpenXR runtime setup and PC-app/cable prerequisites. No physical device, USB test, laptop Link compatibility or Flightline VR runtime was validated. Developer experimental-feature instructions are not ordinary-flight prerequisites. |
| EPIC-XR | https://dev.epicgames.com/documentation/unreal-engine/openxr-prerequisites-in-unreal-engine | Official runtime-prerequisite guidance. Current web documentation is not a pinned Unreal 5.8/plugin compatibility certification; the version-specific page could not be retrieved. |

VR refresh/CPU/GPU/drop thresholds, USB 3.x qualification, seated workflow and release gates are proposed independent Flightline requirements. No native Quest standalone, wireless transport, passthrough, hand/eye tracking or commercial VR certification is implied. D-010 remains open until physical wired hardware and exact software versions are tested.

## Marine extension sources —18December2026

USER-MARINE: user request for a cruise ship docked in Boston and ships on the water. MAR-PORT: Massport Flynn Cruiseport terminal/directions, https://acquia.massport.com/flynn-cruiseport/to-from-flynn-cruiseport/parking-directions (accessed18December2026), terminal address/location only. Exact berth endpoints, vessel archetype/model rights, channels/routes/clearances and lighting references remain to be acquired and checked before implementation. No current vessel occupancy, AIS, bathymetric survey or full FlightGear marine implementation is claimed.
