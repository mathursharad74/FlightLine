# Optional cloud scenery specification and operating guide

This extension implements an optional compact scenery client alongside the existing full offline installation. The user has requested hosting-ready files and has not configured a public host. Production downloads therefore remain disabled until an HTTPS origin is supplied.

## Installation modes

| Mode | Package / entry point | Network behavior |
|---|---|---|
| Full offline | Existing `WindowsBuild-VR-Candidate/Flightline.exe` | Existing local solver IPC; no new downloader or cloud requests |
| Compact, cached offline | `WindowsBuild-Cloud/Launch-Offline.cmd` | Local cache controller only; remote transfer disabled |
| Compact, cloud enabled | `WindowsBuild-Cloud/Launch-Cloud.cmd` | Explicitly configured HTTPS object downloads from the chosen origin |

The full offline installation is never deleted by the cloud installer or cache. Keeping both installations on one PC still uses space for both. The 5 GB limit applies to the compact game installation, not the development workspace, the separately prepared host data, the retained full offline copy, or Windows/graphics-driver caches.

## Storage contract

The maximum game-managed budget is **5,000,000,000 logical bytes**, not 5 GiB of scenery alone. It includes the compact runtime, cooked assets, solver, bootstrap metadata, local manifest, verified cached files, partial downloads, extraction staging, settings and normal logs. Debug symbols remain in the development workspace.

The service measures the immutable core before launch, subtracts it from the available budget, and reserves both compressed and expanded transaction sizes before writing. A safety reserve covers control files and normal runtime growth. A separate 60,000-ready-file / 4MiB serialized-path limit keeps native availability snapshots bounded even when a cache contains many tiny files; absent optional paths have a 1MiB metadata cap. These limits can trigger safe LRU retirement before the byte budget fills. An oversized core is rejected. The configured budget cannot raise the maximum above 5 GB. This is application-managed accounting, not an operating-system disk quota; arbitrary external/user writes and driver caches are not controlled by the client.

When active/read-leased data prevents safe eviction, new downloads defer and the cache status reports the condition. The renderer must not wait for a download to free storage. Previously rendered scenery remains available until an actual replacement is ready; scenery absent from the local cache may remain lower detail or unavailable.

## Thread/process design

```text
Unreal game thread
  -> readiness checks against in-memory availability
  -> bounded local requests / read leases
  -> no HTTP, hashing, decompression or download waits

Unreal cloud-control worker
  <-> atomic local JSON control files
  -> availability snapshots and eviction acknowledgement

Separate low-priority Python cache process / launcher
  -> one bandwidth-limited HTTP transfer at a time
  -> bounded file/chunk verification and extraction
  -> reservation, cache accounting, LRU retirement and atomic publication

Separate JSBSim process
  -> unchanged flight physics and loopback controls
```

The game explicitly runs at normal process priority, even though the cache launcher is below normal. Unreal scenery preparation remains in its existing worker pool. Pending jobs acquire read leases before dispatch, so they stay protected even if the pool is busy.

Cloud mode staggers terrain texture uploads and terrain/city mesh commits. Alternating admission lanes guarantee progress to both groups. Commit counts/resource phases are bounded; a driver call or one expensive mesh registration can still exceed a frame budget. Existing non-download VR stalls are not certified fixed by this extension.

## Tile lifecycle

1. Bootstrap metadata is local and identifies the original source tiles. A manifest-derived source-image presence index keeps imagery selection independent of current cache occupancy.
2. Runtime planners request current and a bounded set of upcoming dependencies.
3. The separate service locates the relevant immutable chunk in the local manifest.
4. It reserves storage, downloads at the configured bandwidth limit, and verifies the chunk hash and exact size.
5. Every archive member must match the manifest path, size and SHA-256. Traversal, extra members, encryption and symlinks are rejected.
6. Verified files are atomically published; native readiness allows normal asynchronous preparation.
7. On eviction, availability is withdrawn first. The service waits for Unreal's acknowledgement and rechecks pending requests/read leases before deletion.
8. Stale/unacknowledged retirement or active readers defer deletion. Interrupted staging is recovered before the next launch.

A missing remote tile is not treated as a permanently corrupt native tile. Unknown optional files can be acknowledged as absent, allowing existing imagery/terrain fallbacks to run. The service uses exponential-style bounded retry delays rather than spinning or blocking rendering.

## Hosting setup

The publisher creates a directory containing `cloud-manifest.json.gz` and immutable `chunks/<sha256>.zip` objects. Preserve source notices. Upload that directory to a static HTTPS hosting location when you choose one; the tools do not create an account, incur hosting charges, publish files or open a public listener automatically.

In `WindowsBuild-Cloud/cloud-settings.json`:

```json
{
  "enabled": false,
  "origin": "",
  "manifest": "cloud-manifest.json.gz",
  "manifest_sha256": "generated-by-publisher",
  "budget_bytes": 5000000000,
  "download_bytes_per_second": 2000000
}
```

After uploading the objects, set `origin` to the HTTPS directory URL and `enabled` to `true`. Keep the shipped manifest/hash pair intact. The origin must not embed a username/password or arbitrary query string. Cross-origin redirects are rejected. Unencrypted HTTP is allowed only for explicitly enabled loopback test fixtures, never an arbitrary production server.

The default bandwidth cap is 2 MB/s; it can be reduced for a shared connection. Actual suitability depends on download speed, latency, route and aircraft speed. Local planner look-ahead does not guarantee unlimited detail at supersonic speed on a slow connection. No remote aircraft telemetry is required by the download API.

## Build and preservation

`Tools/CloudScenery/publish.py` reads the existing offline data without rewriting it, groups bounded immutable objects, records a resumable catalog checkpoint and constructs the compact core. The large unused building-provenance authoring archive remains in the source/offline copy. The publisher does not modify measured heights, imagery, source footprints or their rendering units.

`Tools/CloudScenery/cache_service.py` is copied into the compact package with the existing portable Python runtime. It uses the standard library; the player does not need to install system Python. The cloud build uses the existing cooked asset containers and preserves joystick centering, view preferences, gear/flaps, unlimited fuel, radar and the 5,000-foot route guides.

The unpromoted experimental VR-resolution candidate is not an accepted dependency. Cloud work is based on accepted graphics behavior; performance findings and rejected runs remain recorded separately.

## Acceptance matrix

| ID | Requirement | Required evidence |
|---|---|---|
| CLOUD-01 | Explicit cloud opt-in; full offline retained | Default/offline negative network test and original package/data hashes |
| CLOUD-02 | 5 GB entire managed installation budget | Core+cache+partial+expanded transaction checks, measured compact size, oversized-core refusal |
| CLOUD-03 | No game-thread remote download work | Native readiness path inspection and slow-download runtime tests |
| CLOUD-04 | Immutable verified publication | Exact chunk/member size/hash checks; corruption and traversal rejection |
| CLOUD-05 | Safe read/eviction handoff | Pending leases, late-lease race, generation acknowledgement and no-ack tests |
| CLOUD-06 | Recovery without exposing partial data | Interrupted download, transaction recovery and publication-failure rollback |
| CLOUD-07 | Bounded workload | Single transfer, bandwidth cap, request bounds, phased/fair scene commits |
| CLOUD-08 | Playback/input compatibility | Native VR/input suite and actual connected-device package smoke |
| CLOUD-09 | Cached offline play | Warm cache with remote calls disabled; departure-area visual inspection |
| CLOUD-10 | Failure is visible and nonblocking | Slow/disconnected origin and full-active-cache status; no synchronous renderer fetch |
| CLOUD-11 | Repeatable host artifacts | Publisher report, manifest identity and source/notice preservation |
| CLOUD-12 | Performance evidence is scoped honestly | Matched moving runs with/without transfers; worn VR tests when available; no blanket stutter-free claim |

Code-level tests, paused views and a successful network transfer do not substitute for a worn, focused moving-flight VR qualification. Public hosting is intentionally unconfigured at delivery because the user has requested prepared files rather than deployment.


## Reusable packaging commands

Compile with `python Tools/build_cloud_scenery.py`. Publish with `python Tools/CloudScenery/publish.py --offline WindowsBuild-VR-Candidate --publish CloudSceneryHost --install WindowsBuild-Cloud --runtime-exe Binaries/Win64/Flightline.exe`. The install destination must be empty; the explicit native executable prevents accidentally packaging the older offline binary. Provision and validate with `python Tools/CloudScenery/validate_package.py --seed --flights`. Use the bundled Python paths where system Python is absent. Keep source data immutable when resuming the publisher catalog; use a new output dataset for changed sources.


[Delivered package and measured validation](CLOUD-SCENERY-VALIDATION.md) records current test results and outstanding hardware/hosting qualification.


[AWS hosting setup and deployment review](AWS-SCENERY-HOSTING.md) prepares a private S3 origin and public read-only CloudFront endpoint. No resources are created by the preparation step.
