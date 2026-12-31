# Unreal migration implementation

This is runnable project source, not a compiled or packaged Unreal game. Unreal Engine is required to generate project files, compile the C++ module, open the project and package Windows. No engine was available when this source was authored, so engine compilation and visual validation remain pending.

`FlightlineGameMode` is the default game mode on Engine's Entry map. It creates a basic light, floor and runway. These are explicitly placeholders. The panel is a plain geometric block, not a finished Cessna cockpit. No Boston scenery, realistic cockpit art, or instruments have been ported here yet. Live telemetry is exposed as Blueprint-readable Pawn properties for subsequent cockpit instruments.

`FlightlinePawn` starts the existing portable Python/compiled JSBSim solver hidden, binds its client socket to loopback only, and validates sender address/port, reset identity, required finite numbers and backend errors. It freezes flight on missing, stale or erroneous telemetry. A reset retries until acknowledged and adopts the solver's trim and throttle before subsequent controls. Flight starts paused. Shutdown sends the backend's graceful shutdown action; its existing idle timeout handles orphan cleanup.

The JSBSim bridge exposes metres in east/up/south and radians with `yaw=-heading`, `roll=-bank`. Unreal uses centimetres north/east/up: `X=-z*100`, `Y=x*100`, `Z=y*100`, `Pitch=pitch`, `Yaw=-yaw`, `Roll=-roll`, angles converted to degrees. The last sign matters: Unreal positive roll lowers the right wing. Camera rotation is an independent child transform and never feeds flight attitude.

The solver runs at 120 Hz independently; the game drains queued telemetry each frame and sends the latest input once per frame (maximum 120 sends/sec). The prototype currently applies telemetry without render interpolation; visual smoothness and UDP process behavior must be measured on the installed engine. Global coordinate precision and Unreal world-origin management must be addressed before expanding beyond Boston.

Controls: P pause, R airborne reset, T runway reset, arrows elevator/ailerons (Down pulls up), W/S throttle, A/D rudder, F flap notch 0/10/20/30/40°, brackets trim, Space brakes. Right mouse drag or numpad 4/6/8/2 looks around; C/Home recentres; wheel changes field of view. Losing application focus pauses flight and clears mouse look.

`Flightline.Build.cs` stages every file below `FdmRuntime` as NonUFS so Python binaries, native solver and model XML remain ordinary files accessible by the child process. Source and standard packaged project layouts use `FPaths::ProjectDir()/FdmRuntime`; a folder beside the executable is an additional fallback. Keep all upstream runtime/model licenses when redistributing.

Validation still required: Unreal compilation, source/editor Play-in-Editor, packaged launch from another working directory, sender validation and timeout behavior, pause/reset synchronization, keyboard directions and focus loss, camera independence/limits, runway alignment and eye height, GPU timing and render stability. The existing calibrated JSBSim model remains an approximation; migrating renderers does not improve the aircraft coefficient accuracy.
