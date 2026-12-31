# System specification baseline â€” 2 December 2026

This baseline now elaborates175parent requirements: the original143,20wired Quest3S VR extensions and12marine-traffic extensions requested18December2026. It defines the intended system, not a statement that the existing executable implements it. Game code, assets and executable are unchanged by this documentation pass. Terms **shall** and numeric bounds denote proposed acceptance contracts unless a clause is explicitly marked CURRENT. A documented target is not a FlightGear fact or a flight-test result.

## Reading and authority

1. [System requirements](SYSTEM.md): product obligations, ownership and mode transitions.
2. [Interface control document](INTERFACES.md): frames, clocks, messages, persistence and versioning.
3. Read the affected subsystem: [aircraft and inputs](AIRCRAFT.md), [cockpit and avionics](COCKPIT-AVIONICS.md), [region and airports](WORLD-AIRPORTS.md), [environment and traffic](ENVIRONMENT-TRAFFIC.md), [combat](COMBAT.md), [platform and tools](PLATFORM-TOOLS.md), [Quest 3S USB Link VR](VR-QUEST-LINK.md), or [Boston cruise ship and marine traffic](MARINE-TRAFFIC.md).
4. [Verification procedures](VERIFICATION.md): setups, steps, limits and failure rules.
5. `traceability.json`: every parent ID maps to its detailed clause, system requirements, verification procedure and outstanding decisions. Query it rather than loading every file.

`system-requirements.json` mirrors the normative system table for querying. Each trace row retains the binding parent acceptance and adds an individual boundary/failure fixture; shared clauses do not replace parent-specific criteria. [DECISIONS.md](DECISIONS.md) identifies ten unresolved reference/calibration/scope dependencies. `REVIEW.json` records documentary integrity only. Recheck with `Tools/validate_specifications.py` from the project root; use `--output Docs/FlightGear-Parity/Specifications/REVIEW.json` to refresh it.

Authority order: latest explicit user direction â†’ accepted aircraft/data configuration â†’ these explicit detailed contracts â†’ parent feature outline â†’ historical handoff. A conflicting lower-level document must be corrected; do not silently change behavior or lower an acceptance threshold. Existing behavior explicitly preserved in the combat specification remains unchanged unless this baseline records a proposed migration.

## Classification

- **CURRENT**: behavior inspected in named existing code, not independently revalidated here.
- **TARGET**: proposed implementable contract for the next implementation. Does not imply matching FlightGear's internal design.
- **REFERENCE**: behavior observed in the versioned sources listed in `../SOURCES.md`; distinguish reference aircraft/add-on and engine.
- **TBR**: numeric parameter or algorithm requires reference data/measurement before acceptance.
- **DECISION**: an explicit alternative must be resolved and versioned before dependent code is merged.

All subsystem files are TARGET unless a subsection states CURRENT. None is an exhaustive reverse-engineering result. FlightGear's engine, selected aircraft and third-party add-ons have different capabilities. Dataset accuracy and aircraft fidelity cannot be created through specification alone.

## Controlled records

`traceability.json` does not change implementation status in `../requirements.json`. A row can have detailed design and still be OPEN. Specification review, logic tests, integration tests, visual acceptance and physical-device tests are separate gates. `../STATUS.json` records which gate has actually completed.

For a work unit, select parent IDs, read their detailed sections and interface dependencies, resolve listed blocking decisions, implement, and run the associated procedures. Attach build/data identities and record deviations. Avoid claiming all current parents verified because the link graph is complete.


Optional extension: [Compact cloud scenery, full-install 5GB budget and offline mode](CLOUD-SCENERY.md). Its CLOUD acceptance cases extend the baseline without marking the 175 parity parents complete.
