# Configure a GitHub clone on gamePC

User reports gamePC ready and authorizes connecting the GitHub source clone to the
existing storage host for scenery and backups. This session runs on the storage
host; gamePC execution/authentication/toolchain/VR acceptance require actual
target output. Do not enable a new remote-administration service or claim remote
access. GitHub origin is https://github.com/mathursharad74/FlightLine.

Configure the existing local clone in place without replacing source, Git,
Saved, calibration or custom settings. Detect the installed matching UE5.8
engine; report VS/MSVC/Windows SDK prerequisites. Preserve the existing task if
it belongs to another workspace. Verify authenticated SMB backup and one-file
restore before registering a limited current-user periodic backup. Passwords are
entered through Windows, not configuration or chat.

Scenery stays in a separate local `DevRuntime/Flightline` tree with the existing
asynchronous HTTP cache controller. Copy the35immutable bootstrap files and
source-image catalog once from a hash-pinned read-only RuntimeSeed under
FlightlineSource. Verify the dataset identity, all core hashes and a real HTTP
chunk. No network file reads on the render path and no junction of the working
tree/cache to a remote share. The5GB compact runtime budget excludes the source,
engine, build intermediates and backups. Source backup selection must exclude
DevRuntime, cooked/staged builds and scenery cache.

The first native build must do a fresh cook/stage/archive into a separate owned
local development runtime. Later C++ edits can use a native rebuild and changed
file deployment only if engine/project/Content/Config/build-receipt source
fingerprints still match the last successful cook. Changed cooked inputs force a
new cook. Deploy only owned runtime payload files, preserve Saved/cache/settings,
refuse running games and retain previous changed core files for rollback. Never
copy this PC's calibration or run the player installer as an update mechanism.

Launch via the current cache service with pinned LAN settings, normal-priority
game and separate low-priority downloads. Provide explicit offline and VR modes.
Require matching installed Meta Link/OpenXR on gamePC for VR, and keep a worn
headset performance test separate from source/build/setup unit tests.

Validate clone preservation, settings ownership, bad seed hashes/paths, actual
bootstrap/hash/chunk fetch, backup/restore, task failure reporting, changed-file
deployment/rollback and cook invalidation with isolated fixtures. Host tests do
not install a gamePC task or prove a target build. Record the user-visible clone,
configure, build, play and backup commands plus observed limits before handoff.
