# Flightline dogfight mode

Flightline opens in a paused guns-only encounter above Logan. One clean F-16 starts about 860 m ahead and appears on the left radar display. Neither jet carries missiles. Press **Tab** to lock the contact, then **P** to resume. The opponent weaves, pursues, breaks away at close range and can fire back. **F5** restarts; **F6** returns to free flight at the current position. The airborne and runway reset keys also leave the encounter. Launch with `-FlightlineFreeFlight` if you prefer to start in free flight.

| Control | Action |
|---|---|
| **Ctrl** or Logitech trigger | Fire the gun during a dogfight |
| **Tab** | Lock or unlock the detected radar contact |
| **Space** | Wheel brakes (trigger reverts to wheel brakes in free flight) |
| **P** or joystick button 2 | Fly / pause |
| **M**, **I/J/K/L**, or joystick hat | Look around without steering the aircraft |
| **C** or joystick button 5 | Center the view |
| **G**, **B** | Landing gear, speed brake |
| **W/S** or joystick lever | Throttle |
| **F9**, paused | Calibrate the released joystick and twist center |

The left radar shows a labeled amber F-16 contact anywhere within 5 km. It is heading-up: contacts ahead appear above your aircraft symbol; contacts behind appear below it. The radar automatically steps through 5, 2 and 1 km scales as the enemy approaches, and widens again as it moves away. The current scale is shown at the top of the display.

Look toward a radar contact to see an amber diamond around it, including when looking to the side. Turn the aircraft toward the contact and press **Tab** to lock it. The diamond turns red and the green lead box appears. Put the green nose crosshair inside the lead box and fire a short burst. Rounds inherit your world velocity at launch and respond to gravity, air-relative drag and wind. Tracers draw in the 3D scene, so opaque cockpit surfaces can hide them. The status strip shows health, ammo and hits.

The player's flight model remains JSBSim, with local aerodynamic corrections documented in [F16-DYNAMICS.md](F16-DYNAMICS.md). Enemy maneuvering, gun damage, visual cues and win/loss are game systems. The encounter does not reproduce operational radar, real weapons systems, an aircraft damage model, or the full F-16 flight envelope. The [F-16C cockpit references](F16-COCKPIT-REFERENCES.md) distinguish live instruments from decorative controls.

Run `Tools/validate_player_experience.ps1` with the game closed. The packaged test pilot finds the radar contact, locks it, steers JSBSim via synthetic joystick inputs, fires through the mapped trigger and must win through regular projectile hits. The script also captures 19 cockpit poses, including matched solar comparisons, and three exterior views. It checks freshness, exit status and runtime material errors. Deterministic engine tests separately cover projectile gravity, wind and drag, swept hits and misses, and victory and defeat. Visual review of the captures is still required.
