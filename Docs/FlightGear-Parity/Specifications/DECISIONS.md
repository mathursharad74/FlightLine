# Open design and calibration decisions

These are unresolved dependencies, not permission requests or implemented capabilities. Resolve them with a versioned record containing selected option, evidence, affected IDs and resulting specification changes. Unresolved entries block dependent fidelity/compatibility claims, not independent documentation or implementation.

| ID | Decision / required evidence | Blocks |
|---|---|---|
| D-001 | Select exact F-16 block, engine, mass/stores and cockpit era; reconcile current reconstruction with licensed drawings/photos and public flight data. Preserve guns-only scenario. | Exact aircraft geometry, systems and performance claims |
| D-002 | Select independent implementation versus permitted source reuse; record licenses for every distributed model, dataset, sound and plugin. | Distribution of affected imported content/code |
| D-003 | Pin immutable FlightGear/runtime/aircraft revisions and execute reference scenarios; manual 2024.1.7 alone is insufficient. | Exhaustive behavior/parity claims |
| D-004 | Approve aircraft-specific flight envelopes, actuator limits, fuel/engine tables, failure thresholds, navigation/autopilot and ballistic tolerances from suitable references. | Numerical fidelity acceptance |
| D-005 | Select elevation products, horizontal transforms and geoid grid versions; establish independent vertical checkpoints and accuracy by region. | Six-state elevation accuracy claims |
| D-006 | Select navigation/airport cycle and redistribution route; resolve datum and frequency inconsistencies. | Instrument/airport currency and procedure acceptance |
| D-007 | Select supported script/external-instrument/multiplayer protocols, sandbox capabilities, peer ownership and rates. | Compatibility claims and remote interfaces |
| D-008 | Measure storage, streaming radii, hardware budgets and steady-state memory band; approve per-quality-tier data resolution. | Final performance/storage promises |
| D-009 | Define implementation order and eventual supported aircraft/platform/global-world scope without dropping existing required parent IDs. | Full FlightGear parity release |
| D-010 | Validate Quest 3S USB port/cable/Meta OpenXR runtime and Unreal plugin revisions on the actual laptop; select native refresh/resolution/VR quality/encode profile, memory headroom and instrumented motion-to-photon acceptance. Proposed 72/90 Hz budgets require hardware confirmation. | Wired Quest 3S certification and final VR performance/latency claims |

Proposed numeric targets in these documents may be implemented as engineering defaults, but must not be relabeled as measurements. If evidence changes a target, record old value, new value, reason and affected tests before changing implementation acceptance.
