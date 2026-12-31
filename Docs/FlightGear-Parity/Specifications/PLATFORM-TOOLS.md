# Platform, tools and release specification

All clauses are TARGET. Parent acceptance text remains binding where it adds a specific feature. Cross-platform and global-world parents remain required for a full parity claim even though the first delivery is Windows and the six-state theater.

## PT-PLATFORM

A release manifest shall identify executable, engine, compiler, portable solver, aircraft models, data packs, plugins, settings schema and content hashes. Build instructions shall name prerequisites and exact command lines. Launch shall work from an unrelated working directory with no editor, developer Python or build checkout. Missing dependencies shall produce a readable error with a log location, never a silent background process. The package must retain its adjacent runtime folders; a lone executable is not the deliverable.

Offline play shall initialize without DNS, external sockets or downloads. Optional network integrations shall start disabled and must not block local startup. Loopback solver IPC is a local process interface and shall bind only loopback; its existence must be disclosed without presenting it as a multiplayer dependency. Exit shall stop owned workers and solver processes within the system deadline and shall not kill unrelated programs. Settings writes shall use a temporary file, validation and atomic replacement with recoverable previous values.

Profiles shall declare supported platforms and render backends. Windows acceptance does not imply Linux/macOS support. Portability acceptance needs a native build, input, graphics, solver and package run on each declared platform. Accessibility settings shall include scalable text, independent audio levels, readable contrast and remappable actions; color shall not be the only lock/fault indicator.

## PT-REPLAY

Recording shall include initial state, normalized input events with simulation ticks, random seeds, configuration/data hashes, weather changes, origin shifts, faults and lifecycle events. Replay shall use a separate ownership mode and shall not send live actuator commands. A user must explicitly leave replay before flying. Save-state snapshots shall include continuous solver state, discrete systems state, active scenario generation and compatibility version; do not claim continuity from position/velocity alone.

On load, validate schema, hashes and supported migration before changing the running world. Unsupported aircraft or missing tiles shall report a specific incompatibility and preserve the current session. Deterministic replay means matching a declared same-build oracle/tolerance, not bitwise equality across arbitrary CPUs and library revisions. TBR: snapshot serialization support for the chosen solver and approved numerical tolerances.

## PT-AUTHORING

A property registry shall define each path's type, units, frame, owner, read/write policy, default, bounds and update phase. Tools shall use documented commands rather than mutate solver memory or bypass invariants. Scenario/weather editors shall validate on a copy and commit an atomic generation. Error reports shall locate the field and retain the last valid configuration.

Aircraft, scenery and instrument authoring shall have versioned schemas, examples, validator commands and cooked-package checks. Script support shall define sandbox capabilities, execution budget, deterministic timing and fault isolation. FlightGear Nasal/property compatibility is a separate adapter requirement; a generic script console does not satisfy it. Debug views shall expose state age, frame times, tile queues, device status and source identities without logging credentials or unbounded per-frame dumps.

## PT-NETWORK

Networking is optional and off by default. Enabling it shall require a visible session selection; disabling it returns to an offline session. Remote traffic shall be identified as remote, use timestamped bounded interpolation, and never own the local player's physics. Stale peers shall age out with a visible state rather than extrapolate indefinitely. Reject malformed, oversized, duplicate and incompatible messages before state mutation.

Multiplayer, external instruments, protocol bridges and live-weather integrations each require a separate versioned interface, reconnect policy, authentication/trust boundary and acceptance fixture. Do not expose the internal solver port as a general LAN API. TBR D-007 determines supported external protocols, peer authority and update rates. No claim of FlightGear multiplayer interoperability may be made until a real reference peer exchanges the specified messages successfully.

## PT-PARITY

Aircraft classes require distinct capability profiles and fixtures: rotorcraft collective/cyclic/anti-torque and hover/transition; glider tow/release, sink polar and thermal energy; lighter-than-air buoyancy/ballast/gas state; spacecraft reference frames, propulsion and atmosphere/orbit transition. None is satisfied by relabeling the fixed-wing FDM. Source models, limits and reference scenarios are D-003/D-004/D-009 dependencies; all remain unimplemented until demonstrated.

Carrier/refueling capabilities shall identify benchmark aircraft and moving platform/tanker. Deck contact uses deck-relative velocity and angular motion; catapult/arrest events apply bounded forces through the solver, with latch/release/failure states. Refueling requires rendezvous/contact/disconnect states, contact envelope and rate-limited fuel transfer conserving source/receiver mass. Pause/reset must clear contact ownership without duplicating fuel or attachment forces. These are target interfaces, not claims of present support. Global scenery requires a manifest and working polar/dateline transforms beyond the regional pack; a six-state dataset cannot pass global coverage acceptance.

Pin a FlightGear source commit, manual release, aircraft/add-on revisions and runtime configuration. Catalogue each user-visible subsystem and compare a reproducible scenario. A source directory name proves only that code exists. Record observed behavior, independent implementation choice, unsupported variants and source/license restrictions separately. Do not copy GPL implementation or redistribute assets into an incompatible package without an approved reuse route.

Every parent shall map to detailed clauses and procedures. A completed implementation needs build-specific evidence; documentary coverage alone is not a pass. Every required missing platform, global coverage capability, aircraft system or tool remains an explicit gap. Scope reduction requires a named product decision and changes the parity claim; it cannot be hidden in a footnote or replaced by a decorative control.

## PT-QUALITY

Performance fixture: RTX 5060 Laptop 8 GB, 32 GB system RAM, connected power, recorded driver, resolution, graphics settings, thermal state and package hashes. Proposed target: median frame <16.7 ms, p95 <22 ms, p99 <33 ms; investigate every repeated >250 ms stall. Record full frame distributions and game/render/GPU/IO timing; stationary FPS does not satisfy moving-flight acceptance. Proposed memory ceilings: VRAM 7 GB and process working set 24 GB. These budgets require D-008 validation on the actual PC before final release commitments.

Run a 60-minute mixed Boston/dense-city/airport/rural route with repeated cockpit look, weather transitions and encounter resets after a documented warm-up. Record first-run shader/asset costs separately from warmed results, without deleting unfavorable samples. Queue sizes, tile generations and live projectile/actor counts must remain bounded; after repeated resets memory must return within a measured steady-state band (TBR D-008). Instrumentation overhead shall be measured.

Visual acceptance shall inspect the actual packaged renderer at front/oblique/side/rear/lean poses, sun directions, dusk/night, rain/snow and near/far scenery transitions. Classify gaps, faceting, normal discontinuities, z-fighting, temporal shimmer, glass sorting, shadow leaks and clipping separately. Compare fixed-camera crops to variant-specific references. No screenshot existence flag or automated finite-value test proves realism. Preserve failed captures and the reviewer disposition.

Release gates: schema/link review; deterministic logic; subsystem integration; physical device; packaged moving-play performance; human visual/audio review; offline clean-machine launch. Each report shall name artifact hashes, inputs, expected/actual results, limits and reviewer. New source changes invalidate affected package evidence until rebuilt and retested.
