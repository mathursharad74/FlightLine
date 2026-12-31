# Logitech Extreme 3D Pro — 10 November 2026

Flightline starts paused. The on-screen banner identifies whether the joystick is detected; click **Fly**, press **P**, or press joystick button **2** to resume. If the flight solver stops responding, **Retry flight solver** starts a fresh paused sortie. Repeated missing joystick samples still pause flight for safety.

For the current fighter build, joystick buttons 3/4 adjust the speed brake instead of flaps. See [FIGHTER.md](FIGHTER.md). The table below preserves the original Cessna mapping.

Windows USB device VID 046D/PID C215 is supported through WinMM. No additional input plugin or network access is required.

| Control | Action |
|---|---|
| Stick | Pitch and roll; back pitches up |
| Twist | Rudder |
| Lever | Throttle; move it to take over |
| Hat | Look around |
| Trigger | Hold brakes |
| Button 2 | Pause/resume |
| Buttons 3 / 4 | Flaps one detent down / up |
| Button 5 | Recenter view |
| Button 6 | Toggle mouse/touchpad look |
| F9, paused | Save released stick/twist center |

Release the stick and twist before F9. Center calibration persists in Saved/Controls/Logitech046D-C215-center.txt. Factory center is used until explicitly calibrated; startup never silently learns a held position. A 7% center dead zone suppresses jitter. Active keyboard axis inputs take priority.

Disconnect or input older than 250 ms pauses flight and clears controls. Reconnect does not replay held buttons or immediately apply an unmatched throttle lever. Focus loss and the weather menu block joystick flight input. Windows USB polling runs on a worker at approximately 100 Hz, off the game thread.

17 Unreal automation tests passed with zero warnings, including synthetic mapping and pawn integration checks for signs, button edges, throttle pickup, focus/menu blocking, reconnect and invalid/stale input. Full physical travel and button operation require a hands-on check; synthetic tests do not prove that the hardware was moved.

Packaged hardware read verified: 570/570 connected samples, normal exit 0. Rudder read +0.539 throughout: release stick/twist and press paused F9 before use. No button presses/full travel were observed. Evidence: WindowsBuild/Flightline/Saved/Validation/unreal-joystick.json and joystick-status.png.
