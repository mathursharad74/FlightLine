# GitHub source repository

The user authorizes uploading all Flightline source code to their existing
repository: **https://github.com/mathursharad74/FlightLine**. GitHub's repository
API reports it is **public**, empty and uses `main` (31December2026); retain its
existing visibility rather than creating another repository or changing privacy.
Do not overwrite any remote history that appears before the push. Confirm the
authenticated account/write permission through GitHub before pushing, preserve
third-party notices and do not invent a project-wide open-source license.

Include Source, Config, Content, Build, FdmRuntime, authored Tools, Docs,
SceneryProfiles, root authoring/launch files and source scripts within
SourceAssets. The bundled Python/JSBSim runtime dependencies are included where
already supplied in FdmRuntime; preserve their licenses. The Unreal installation
and Windows C++ toolchain are separate. Large geographic datasets, generated
scenery, installer/build history, machine tool distributions, logs, Saved,
calibration, cloud settings and credentials are excluded. This is the source
repository, not an upload of the whole storage drive or a ready-to-play game.

The source archive on the LAN host retains external data at
`\\192.168.1.5\FlightlineAssets`; the read-only compact authoring seed and
versioned backups use separate shares. GitHub source history complements those
backups; a Git commit does not save uncommitted files or recreate excluded
geographic datasets. Retain the LAN scenery downloader and Offline mode.

Before the first commit: enumerate the exact staged paths, sizes and blob hashes;
check for credentials/private-key material without printing matched values;
verify all authored code is included, no personal/generated data is staged and no
file exceeds GitHub's ordinary Git limit. Record the audit locally under ignored
Saved/GitHubPublish. New source files must respect the opt-in root policy and the
explicit machine-local exclusions. No Git LFS paid quota or subscription is
enabled by this initial source push.

Use the official GitHub CLI browser/device sign-in and OS secure credential
storage. Never request a pasted password/token, print a token or use insecure
credential storage. Verify repository privacy and the remote branch commit after
pushing. A local commit alone is not a completed upload. If sign-in is pending,
finish the local preparation but report that the remote push is pending.

On gamePC: clone the selected repository to a local SSD directory, open that local
folder in Codex and follow GAMEPC-DEVELOPMENT.md. The one-time LAN seed setup
expects a new empty folder, so do not point it at an existing clone. Use the new
Tools/Development/Configure-Clone.cmd or Clone-On-GamePC.cmd for clone-aware
scenery/backups and local Dev-Build/Dev-Play iteration. Detect
the matching Unreal installation, verify external scenery/cache dependencies and
test locally before claiming target readiness. Do not replace a working gamePC
workspace with a fresh clone merely to update it; commit/push/pull reviewed changes
and build locally instead of reinstalling NSIS.
