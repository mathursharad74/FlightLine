# Current environment suite — 26 October 2026

Use Tools/validate_unreal.ps1 for the current14 required engine identities, including RoadSurfaceContact and VegetationUVStreaming. Inspect counts, warnings and fresh reports; the older four-test cockpit list below is a historical subset. Current full results are in Saved/Automation/Flightline/index.json.

After successful packaging, run each fixture separately with -RenderOffscreen -ResX=1920 -ResY=1080 -unattended. Flags: -FlightlineWeatherValidation, -FlightlineWeatherMenuValidation, -FlightlineVegetationValidation, -FlightlineTrafficValidation, -FlightlineCloudBenchmark and -FlightlineRunwayLightValidation. Each requests its own images/report under packaged Saved/Validation and exits. Wait for the actual inner game process to exit before starting another GPU fixture; the launcher may return immediately. Inspect pixels and fresh runtime logs, not just counters. Menu capture includes Slate UI; other captures omit it.

Material preparation: Tools/prepare_environment_materials.py verifies graph connections and reads back assigned cloud textures. Unreal5.8 texture-parameter setter has an unreliable false return even on success. NullRHI preparation is not target-platform shader acceptance; check SM6 cook logs and packaged images. Native cloud base defaults contain placeholder textures; retain the real engine instance texture overrides.

Actual source/build/packaged evidence and limitations supersede dated reproduction examples below. No repeated compilation is required after prose-only changes.

---
# Build and validation runbook

Commands below use PowerShell from the project root. These are reproduction instructions; this documentation task did not rerun them. Read current scripts before adapting them. Do not run expensive render/build tests merely to edit prose. Close the game before overwriting WindowsBuild binaries. Preserve source/editor changes before closing tools.

## Baseline environment

- Windows 11 PC; RTX 5060 Laptop GPU with 8 GB dedicated VRAM, 32 GB RAM, Intel Ultra 9.
- Unreal 5.8.3 installed at `C:/Program Files/Epic Games/UE_5.8`.
- Visual Studio 2022 Build Tools and Windows SDK; existing logs record MSVC 14.44 and SDK 10.0.26100.
- Source `Flightline.uproject`; Windows Development package; D3D12 + SM6/VSM/Lumen/TSR at 1920×1080 Epic quality.
- Portable Python 3.12.10 and JSBSim 1.3.1 included in FdmRuntime. Runtime paths come from the project/packaged root, not the current working directory.

## Build

```powershell
& ./Build-Unreal.ps1 *> Saved/handoff-editor-build.log
# After the editor build succeeds, package; -ImportAssets is optional and mutates assets.
& ./Build-Unreal.ps1 -Package *> Saved/handoff-package.log
```

The build script discovers the 5.8 engine or accepts `-EngineRoot`. Packaging runs BuildCookRun with build/cook/stage/pak/archive. The canonical archive folder is WindowsBuild; an explicit alternate ArchiveDirectory produces a separate package. Read the exit code/log and require `BUILD SUCCESSFUL`. Compile success alone does not establish a cooked, launchable game. Maintain adjacent Engine/Flightline folders and the NonUFS FdmRuntime.

Stage/import/rebuild scenery only when its inputs change. Tools/Stage-Assets.ps1 copies validated raw assets; import_assets.py configures Unreal textures; build_scene.py saves the Logan map; cockpit material scripts update named assets. Read SOURCE-INDEX and source guides for scope. Do not blindly rerun all Python scripts over authored maps or private configuration.

## Solver and transport

```powershell
& ./FdmRuntime/python/python.exe ./FdmRuntime/validate_fdm.py
& ./FdmRuntime/python/python.exe ./FdmRuntime/validate_transport.py
```

Inspect generated report freshness and failed checks, beyond process completion. Existing reports include trimmed 120-second cruise at 95±0.5 kt and altitude at 600±2 m, lateral stability, mass/fuel, finite integration, control signs, fuel consumption and selected envelope tests. Distinguish force-curve quasi-static stall estimates from dynamic flight. Transport checks include an unrelated working directory, startup, reset acknowledgement/idempotence, pause, sequencing, loop rate and shutdown. These do not certify 170B handling.

## Editor automation

```powershell
$project = Join-Path (Get-Location) 'Flightline.uproject'
$report = Join-Path (Get-Location) 'Saved/Automation/Handoff'
& 'C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe' `
  $project -NullRHI -unattended -nop4 `
  '-ExecCmds=Automation RunTests Flightline;Quit' `
  '-TestExit=Automation Test Queue Empty' "-ReportExportPath=$report" `
  *> Saved/handoff-automation.log
```

Require a fresh index.json, zero failed/notRun tests and all four named tests. `Tools/validate_unreal.ps1` is an existing wrapper, but its minimum completed count of two is weaker than the current four-test requirement. Verify exact test names rather than trusting that threshold alone.

| Test | Meaning / limits |
| --- | --- |
| Flightline.Cockpit.GaugeCalibration | Instrument mappings against known values; does not prove artwork/readability |
| Flightline.Cockpit.OpaqueCabinCoverage | 63 opaque-direction ray tests from nine legal eye positions; excludes intentional windows; tests actual procedural triangles, not all rendering conditions |
| Flightline.Cockpit.RenderMeshIntegrity | Finite positions/UVs, indices, nondegeneracy, orthogonal shading basis, clockwise agreement with Epic's fixture and assigned project materials; does not prove absence of depth overlap, temporal faults or imported-mesh visual faults |
| Flightline.Pawn.TelemetryResetAndIndependentView | Conversion/reset/readiness, real child FDM pause/resume/shutdown, head/zoom limits and mouse-state independence; does not prove actual native button clicking |

## Packaged diagnostics

Run each mode with a 180-second deadline. The example polls in short intervals and reports progress every 30 seconds. On timeout it records the mode/PID and relevant evidence paths, then fails without terminating any process. Inspect the identified process and logs before deciding on cleanup or another run.

```powershell
$exe = Join-Path (Get-Location) 'WindowsBuild/Flightline.exe'
$validation = Join-Path (Get-Location) 'WindowsBuild/Flightline/Saved/Validation'
$gameLogs = Join-Path (Get-Location) 'WindowsBuild/Flightline/Saved/Logs'
$timeoutReport = Join-Path (Get-Location) 'Saved/handoff-diagnostic-timeout.json'
foreach ($mode in @('Cabin','Motion','Capture','Benchmark')) {
  $flags = switch ($mode) {
    'Cabin' { '-FlightlineCapture -FlightlineCabinCapture' }
    'Motion' { '-FlightlineCapture -FlightlineMotionCapture' }
    default { "-Flightline$mode" }
  }
  $process = Start-Process -FilePath $exe -PassThru -WindowStyle Hidden `
    -ArgumentList "$flags -windowed -ForceRes -ResX=1920 -ResY=1080 -unattended" `
    -WorkingDirectory 'C:/Windows/Temp'
  $timer = [System.Diagnostics.Stopwatch]::StartNew()
  $nextProgress = 30
  while (-not $process.HasExited -and $timer.Elapsed.TotalSeconds -lt 180) {
    Start-Sleep -Milliseconds 500
    $process.Refresh()
    if ($timer.Elapsed.TotalSeconds -ge $nextProgress -and -not $process.HasExited) {
      Write-Host "$mode still running: PID $($process.Id), $([int]$timer.Elapsed.TotalSeconds) seconds"
      $nextProgress += 30
    }
  }
  if (-not $process.HasExited) {
    [ordered]@{
      mode = $mode
      processId = $process.Id
      timeoutSeconds = 180
      observedUtc = [DateTime]::UtcNow.ToString('o')
      executable = $exe
      validationPath = $validation
      logsPath = $gameLogs
      processTerminated = $false
    } | ConvertTo-Json | Set-Content -LiteralPath $timeoutReport -Encoding utf8
    throw "$mode timed out after 180 seconds; PID $($process.Id) remains running. Inspect $timeoutReport and $gameLogs."
  }
  if ($process.ExitCode -ne 0) {
    throw "$mode failed with exit code $($process.ExitCode). Inspect $gameLogs and $validation."
  }
}
```

Cabin/Motion require `-FlightlineCapture` as well as their specific flags. Each diagnostic run exits automatically. Reports/images live in WindowsBuild/Flightline/Saved/Validation. Do not run CPU asset builds/editor automation during GPU benchmarking. Allow progress updates during long runs and check process completion/error logs. A hidden launch still renders the diagnostic fixture; verify captures and adapter rather than inferring success from window visibility.

| Mode | Evidence |
| --- | --- |
| Cabin | 12 views: forward wide at FOV 105, left/right, rear, roof/floor, extreme leans, close panel at FOV 40 and oblique at FOV 60; unreal-cabin-gap-review.json |
| Motion | 30 seconds of continuous head/airframe/zoom/lean motion, six samples; unreal-motion-review.json; no camera cuts during motion |
| Capture | Six cockpit/paused-repeat images and measured RGB deltas; unreal-capture-stability.json |
| Benchmark | Logan/Harbor/Downtown moving camera routes, five seconds warmup plus five seconds measured per route, three images; unreal-performance.json |

Require all 27 files to be saved, existing and fresh, with the correct adapter/RHI/resolution and clean shutdown. Inspect images visually: forward/default view, close/oblique gauges, vents/yokes/pedals, roof/crown/firewall/sidewall seams, maximum lean, glass, material seams and motion. Verify alpha/label draw order and face-to-bezel centers. Look for flashing continuously when possible; sparse images cannot rule out all transient faults.

Latest release baseline: 341 procedural components, 72,593 vertices, 101,959 triangles; 4/4 tests; 27 images. Frame-time median/p95/GPU median in milliseconds: Logan 14.10/15.31/12.04, Harbor 15.28/16.48/13.27, Downtown 16.31/17.77/14.39. Paused mean RGB deltas are 0.309/0.342 bytes, with maxima of 27/51. These reflect short temporal-render checks, not invariant zero change or long-flight performance. Compare the same camera/workload/settings/power state; do not attribute every FPS difference to code.

## Native usability / acceptance checks still needed

1. The normal package opens paused; clicking Zoom in/out does not steal keyboard focus; Q/A directions/bounds agree.
2. The free cursor can reach Exit; RMB look captures only while held; release/Esc/focus loss return the cursor; Alt+Tab leaves neither a captured mouse nor held controls.
3. P resumes only when FDM is ready; resets adopt trim/throttle; no orphan backend remains after Exit.
4. Compare the default pilot eye with references, yoke/pedal visibility and head-lean limits.
5. Observe an actual native Exit click. Do not infer it from code or state-unit assertions. The previous attempt was interrupted.

Use available computer-use tooling/skill if necessary. Do not claim desktop observation without a screenshot/window state or human check. Avoid unrelated user desktop actions. Stop only identified Flightline processes when needed; do not kill all Python/Unreal processes indiscriminately.

## Release record

Update the current section of VALIDATION.md with source/package identity, test names/counts, report paths, render review, measured settings/adapter, performance/scope and limitations. Keep older results labeled historical. Copy updated README, validation, reference and license guides into WindowsBuild/Docs. Reopen the normal build paused only when launching is within the requested workflow; diagnostic flags do not belong in the user launch.

