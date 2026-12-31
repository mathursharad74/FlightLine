# Move development to gamePC

## Recommended: GitHub clone workflow

For a GitHub checkout, use this workflow rather than the older empty-folder seed
copy below. On gamePC open `\\192.168.1.5\FlightlineSource` in File Explorer and
authenticate as the host account `Bose-Lenovo-Tst\Bose` with its Windows password
(not a PIN). Run `Tools\Development\Clone-On-GamePC.cmd` from that share. It finds
Git, including Git bundled with the current user's Codex runtime, and clones to
`%USERPROFILE%\Documents\FlightlineDev`. An existing matching clean clone is
fast-forwarded; local edits and unrelated folders are never overwritten.

If you already cloned manually, run these inside that local clone after updating:

```powershell
git pull --ff-only
.\Tools\Development\Configure-Clone.cmd --warm-start
```

Configuration verifies the shared asset/bootstrap receipt, copies only the small
immutable scenery indexes/catalog to `DevRuntime`, warms the local Boston cache
using hashed HTTP chunks, checks a source backup and project-file recovery, and
registers the existing limited current-user backup task. It preserves source,
local saves/calibration and existing runtime preferences. No game installer runs.
Setup proof is written locally and to the authenticated backup share, so the host
can distinguish actual target execution from host tests. Setup can take several
minutes; progress is printed. Open the local FlightlineDev folder in Codex.

Install **matching Unreal5.8.3** through Epic Games Launcher and **Visual
Studio2022** with **Game development with C++**, the MSVC x64/x86 tools and a
compatible Windows SDK if the report says they are missing. Storage setup can
finish without them, but building cannot. Codex alone is not a C++ compiler or
Unreal installation. See [Epic's Visual Studio setup guide](https://dev.epicgames.com/documentation/unreal-engine/setting-up-visual-studio-development-environment-for-cplusplus-projects-in-unreal-engine).
Do not change the project's engine version to the latest installed engine during
migration. Use `Configure-Clone.cmd --engine-root "D:\Epic\UE_5.8"` for a different
install folder. Development storage includes the engine/intermediates separately
from the5GB compact play-runtime budget.

Once the tools are installed:

```powershell
.\Tools\Development\Dev-Build.cmd
.\Tools\Development\Dev-Play.cmd
```

The first build compiles the editor/game and performs a fresh cook/stage. Later
C++ edits rebuild and update the owned local runtime; changed assets, config,
module build rules, engine fingerprint or damaged core files cause another cook.
Use `Dev-Build.cmd --cook` to request a fresh cook explicitly. Do not keep the
development game running while deploying. Updated payload files have rollback
copies under Saved/DevelopmentRollback; personal Saved/scenery/cache/settings
remain separate. A missing/mismatched build blocks Play rather than silently
running old code. Use `Dev-Play.cmd --offline` for cached-only scenery and
`Dev-Play.cmd --vr` only after Meta wired Link/OpenXR is configured on gamePC.
Use `Backup-Now.cmd` manually as needed; automatic backup remains current-user
and password-free. These commands never use NSIS to update the game.

The helper's compile/cook logic is fixture-tested and the host bootstrap/chunk
transfer was exercised. That does not prove a successful first gamePC compile,
its real scheduled task, a headset session or acceptable VR frame times. Check
Saved/DevelopmentStorage/clone-setup-proof.json, build logs under
Saved/DevelopmentBuilds and the target's actual gameplay. The host receives a
minimal successful build receipt on the private backup share.

## Older alternative: initial source seed copy

The storage host is `Bose-Lenovo-Tst`, currently `192.168.1.5`. Three dedicated encrypted SMB shares are active for the Windows identity `Bose-Lenovo-Tst\Bose` (Windows activation and readback completed31December2026; gamePC is not ready and remains untested):

| Share | Purpose | Network access |
| --- | --- | --- |
| `\\192.168.1.5\FlightlineSource` | Approximately452MB verified development seed | Read only |
| `\\192.168.1.5\FlightlineBackups` | Versioned authoring snapshots and deduplicated file objects | Change |
| `\\192.168.1.5\FlightlineAssets` | Existing large SourceAssets archive, without another copy | Read only |

Share activation requires the host's Windows administrator consent using `Enable-Development-Storage.cmd`. The script does not create accounts, set passwords, enable guest access, enable SMB1, change the network profile, or enable the broad Windows file-sharing rule group. Its TCP445 exception is scoped to this host IP, Wi-Fi and192.168.1.0/24; TCP445 serves Windows SMB generally, while individual share ACLs determine accessible folders. Existing administrative shares are not changed. It also enables the previously authorized narrow TCP8766 scenery rule. Check `Saved/DevelopmentStorage/sharing-status.json` and the actual share/firewall readback before reporting success.

The first activation retry exposed Windows PowerShell5's Restricted execution policy. The successful activation used the installed PowerShell7 runtime under its existing RemoteSigned policy; neither policy was changed. Host activation launchers now use the path recorded in `Tools/Development/admin-shell.json`. Refresh that host-only configuration if its runtime is replaced. The gamePC CMD setup uses bundled Python and registers its task through PowerShell commands; it does not require relaxing script execution policy.

## On gamePC

1. Use the same local network. In File Explorer open `\\192.168.1.5\FlightlineSource`. If prompted, use **this host's** `Bose-Lenovo-Tst\Bose` account and its Windows password, not the PIN used to unlock gamePC. Do not paste passwords into chat or scripts. Windows Credential Manager can remember credentials if you choose that option; these scripts never save a password. If the host account has no usable network password, stop and configure account authentication through Windows rather than enabling blank-password/guest access.
2. Double-click `Tools\Development\Setup-GamePC.cmd` from the source share. Default destination is `%USERPROFILE%\Documents\FlightlineDev`, a new local folder. It checks all seed hashes, creates per-PC settings, backs up the workspace, checks recovery of the project file, and registers a limited current-user task. Existing nonempty folders are not overwritten.
3. The task is triggered every five minutes while you are signed in, without a saved task password. Slow runs may take up to15minutes; overlapping runs are ignored. Automatic backup uses below-normal process priority and defers if `Flightline` is already running; manual `Tools\Development\Backup-Now.cmd` remains available. An authenticated SMB session must be available. Network failures preserve local files and write a local error report; failed snapshots are never promoted. Resume a fully copied managed setup with `Setup-GamePC.cmd --resume` if only backup/task registration failed. Do not delete or reset local source to retry.
4. Open the **local** FlightlineDev folder in Codex. Its generated `AGENTS.md`, project skill and design/status documents provide the handoff. Install the matching Unreal version and Windows C++ toolchain on gamePC; these are separate from the player install. Neither the toolchain nor gamePC's headset/joystick is qualified by host tests.
5. Build the editor locally: `./Build-Unreal.ps1 -EngineRoot 'C:\Program Files\Epic Games\UE_5.8'`. Open Flightline.uproject and use editor Play for iteration. No NSIS installer is involved. The seed omits bulky geographic data and generated output; the first gamePC session must connect its local scenery/cache dependencies before treating editor scenery as complete. For representative VR/performance tests, stage a separate local Development runtime and review the existing machine-specific packaging scripts before use. Do not overwrite a running executable, mix unmatched cooked assets, or copy the host calibration into gamePC.
6. Keep the local playable client using the HTTP scenery cache at `http://192.168.1.5:8766/`; it is independent of source backups. Do not run the executable or synchronously stream scenery from SMB during VR. Installers are for initial player setup/distribution, not each edit/build.

## Backup and restore

`dev-settings.json` is local and excluded from authoring backup. Set `backup_store`/`backup_client` there if this host IP changes, then verify the connection. Successful snapshots live under `FlightlineBackups\clients\<gamePC-name>\snapshots`. Each JSON manifest records the files in that version; shared immutable objects hold their contents. An unchanged snapshot adds no duplicate file objects. No automatic deletion/pruning runs. The object store has a10GB quota and keeps5GB disk headroom; reaching either reports a failure rather than deleting versions.

Check `Saved/DevelopmentStorage/last-backup.json` for the most recent success and compare error timestamps in `last-backup-error.json`. `setup-proof.json` distinguishes a copied seed, a checked remote project-file recovery and a registered task. Task registration alone does not establish a successful subsequent scheduled run.

Restore from gamePC into a **new empty directory**, for example:

```powershell
./FdmRuntime/python/python.exe ./Tools/Development/backup_source.py restore --store '\\192.168.1.5\FlightlineBackups' --snapshot '\\192.168.1.5\FlightlineBackups\clients\YOUR-PC\snapshots\VERSION.json' --destination "$env:USERPROFILE\Documents\FlightlineRestore"
```

All restored file hashes are checked. Existing workspace files are not overwritten. Deleted files remain available in older snapshots. The backup intentionally excludes Saved/joystick calibration, credentials, generated game/build/cache data, machine-specific tool distributions and geographic archives; those large archives remain on the host. Preserve personal settings separately if wanted. Snapshots on this disk are not a separate-disk/disaster or ransomware-proof backup.

Stop the automatic task with Task Scheduler's **Disable** for `Flightline-Authoring-Backup` when needed; do not delete backup versions to pause it. No automatic task is installed on the storage PC for gamePC.
