# Compact cloud client: delivery and validation

The separate compact client is prepared in `WindowsBuild-Cloud`. Start `Launch-Offline.cmd` for the bundled, verified Boston/Logan cache. The existing full `WindowsBuild-VR-Candidate` installation is retained unchanged. The compact client is approximately 1.98 GB after testing and manages a maximum 5,000,000,000 logical bytes including its core, metadata, cache and transaction workspace. Separate offline, development and hosting files still occupy their own disk space; Windows/driver caches are excluded from application accounting.

`CloudSceneryHost` contains 5,177 immutable chunk objects for 345,063 bulk files and a pinned manifest, with source notices and hosting instructions. The prepared directory is approximately 18.5 GB. Nothing is uploaded. Production settings are disabled with a blank origin. After choosing and uploading to a static HTTPS host, configure the origin and explicitly enable cloud mode. Cached offline mode never fetches missing regions; the separate full offline installation supplies complete existing regional coverage without a host.

## Executed checks

- Native: 46 tests passed,0 warnings,0 failures, including original controls/VR/solver contracts and cloud budget/readiness/admission rules.
- Cache: 28 fault/pressure tests passed, including offline negative transport, corruption, traversal, interrupted transactions, active and late read leases, missing generation acknowledgement, storage peaks, metadata capacity, process exit detection and exclusive installation ownership.
- Publisher: 1 isolated roundtrip integration fixture passed, including correct native binary, disabled defaults, original source preservation, source-image catalog, chunk identity and exact member bytes.
- Packaged offline startup: solver ready, 8 regional terrain publications and inspected visible imagery/map/cockpit; zero fixture HTTP requests; calibration, session and graphics preferences restored byte-for-byte. Joystick reported disconnected, so USB detection and physical deflections are not accepted by this test.
- Cooked asset hashes match the retained offline package. Its executable remains SHA-256`aaf337a35ed9358441955610c18af87b95ab546d46d815b99de5323f9aacd241`.

## Moving desktop measurements

Final service revision, two flights lasting 60 seconds on the RTX 5060 Laptop GPU, normal visible renderer, approximately 9.9 km per flight, JSBSim ready and approximately 5,010 ft altitude. The explicit diagnostic automation pilot uses neutral axes without changing saved calibration. The first 10 seconds are reported separately rather than discarded without record.

| Measurement | Cached offline | Cloud at 500 KB/s plus 350 ms fixture latency |
|---|---:|---:|
| Median wall frame |16.69ms|16.66ms|
|95th percentile|20.15ms|20.06ms|
|99th percentile|21.80ms|21.66ms|
| Maximum after warm-up|38.05ms|33.00ms|
| Frames above 50 ms after warm-up|0|0|
| Startup maximum|63.50ms|70.27ms|

Five HTTP requests ran during the final cloud flight. Both flights passed the declared desktop regression gate. The earlier pair lasting 120 seconds, retained before the metadata-cap addition, also held approximately 60 FPS with 14 cloud requests and no 50 ms post-warm-up frames. Cloud can add arriving detail, so these are practical moving-play comparisons rather than an isolated proof that transport is the only variable.

## Remaining qualification

Current-build worn, focused Quest 3S USB Link flight has not been completed. Desktop VSync measurements do not establish native 72 Hz/90 Hz compositor delivery, eliminate tearing, or certify comfort. Existing VR shimmer/stutter reports remain open. Physical joystick acceptance also awaits a connected device. Code-level compatibility and preserved calibration are not a substitute for hardware deflection tests.

There is no public HTTPS endpoint yet, so deployed-host availability, real WAN behavior and costs have not been tested. Slow links or supersonic travel can outrun downloads; missing detail defers without a synchronous renderer fetch. Source datum/detail limitations remain those of the existing regional dataset.

Machine-readable evidence: `Saved/Validation/CloudScenery-20261219/readiness.json`, native report, cache/publisher logs and actual packaged flight reports. Rejected early attempts remain in their separate directories; they are not counted as successful performance runs. The readiness record, not a generic parity claim, identifies the delivered binary and preserved data.
