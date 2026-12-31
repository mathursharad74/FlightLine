# Fighter migration — 10 November 2026

The default aircraft is now an F-16-inspired single-seat jet using the public JSBSim F-16A Block 32 and F100-PW-229 models. It has turbine spool dynamics, augmentation, retractable gear, automatic leading-edge flaps and speed brakes. The civilian cockpit source remains for historical tests; the game instantiates the fighter cockpit.

The fighter supports free flight and a one-opponent, guns-only [dogfight mode](DOGFIGHT.md). It is an approximation of the airframe and cockpit, with a simplified avionics suite. Flight, attitude, fuel, engine, gear and speed-brake readouts use solver telemetry. The HUD is aircraft-fixed, not optically collimated. Cockpit geometry and turbine audio are original approximations. See [F-16C cockpit references](F16-COCKPIT-REFERENCES.md) and the [dynamics audit](F16-DYNAMICS.md).

## Controls

Starts paused at 300 KIAS and 5,000 ft MSL (or above local terrain). P resumes; Esc pauses and frees the cursor. Logitech stick/twist/lever and hat remain supported. Release stick/twist and press paused F9 to save center. Move the lever to engage power.

| Control | Action |
|---|---|
| Arrows / stick | Pitch and roll |
| W/S / lever | Throttle |
| Z/X / twist | Rudder |
| G | Gear up/down |
| B | Toggle speed brakes |
| F | Cycle manual trailing-edge flaps0/25/50/75/100%/0 |
| Shift+F / joystick4 | Retract one flap detent (stops at0) |
| Joystick3 | Extend one flap detent (stops at100%) |
| Space / trigger | Wheel brakes |
| Joystick 2 / 5 / 6 | Pause / recenter / mouse look |
| M, I/J/K/L, hat | Mouse or keyboard/hat look |
| Q/A | Zoom in/out |
| C/Home | Recenter |
| R / T | Airborne / runway reset |
| V | Offline weather menu |

The upstream throttle gain reaches maximum dry power at 50% lever and enters augmentation above that. Start gently. Leading-edge flaps remain automatic. Trailing-edge flaps use the original automatic schedule until F/Shift+F or joystick3/4 selects manual simulator assistance. Manual detents command0/5/10/15/20degrees through the existing actuator; extension is inhibited at/above250KIAS, while retraction remains available. Reset restores automatic control. B speed brake is independent. This manual mode is a simulator control aid, not an exact production F16 cockpit switch. Speed-brake travel is limited with gear down. Instruments use knots, N2 percent and fuel pounds. Legacy EngineRPM carries N2 times100 only for audio compatibility.

## Sources and validation

- [Pinned JSBSim model](https://github.com/JSBSim-Team/jsbsim/blob/911b2d48ce934da183556983ec60b2069faa46fb/aircraft/f16/f16.xml); source/provenance/licenses retained under FdmRuntime/models.
- [USAF visual description](https://www.af.mil/About-Us/Fact-Sheets/Display/Article/104505/f-16-fighting-falcon/): bubble canopy and side stick. No photographs or commercial cockpit textures copied into assets.
- Saved/Validation/fighter-fdm.json records steady flight, input signs, engine, gear, speed-brake and weather regression. It does not validate the full envelope, spins, landing or control forces.

Earlier Cessna performance reports apply only to the retained C170B model. Graphics acceptance is recorded in VALIDATION.md after packaged checks. Scenery fidelity and stutter limits remain.
