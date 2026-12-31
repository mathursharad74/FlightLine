# Aircraft, control inputs and systems

Refines INPUT-01..08,FDM-01..12,SYSTEMS-01..08. Uses SYS-003..010,SYS-014..015 and ICD-01..06. These targets require configuration-specific implementation; the current F-16 is an approximate public model with documented local fixes.

## AC-INPUT: control pipeline

Per device: DISCOVERING→CONNECTED_UNCALIBRATED or CONNECTED_READY→STALE→DISCONNECTED. Discovery retries once per second when absent; polling target100Hz on worker. Failed API reads do not fabricate new samples; retain last sample only until its original age reaches250ms. Debouncing may tolerate transient reads but must not refresh stale timestamps. A persistent disconnect pauses the system.

Centered axis: normalize separately on each side of calibrated center C using min/max endpoints; apply deadzone D to magnitude, then rescale remaining magnitude by(1-D). Validate min<C<max,0≤D<1 and finite fields. Default D=.07 for the existing Logitech profile only. Endpoint/center learning requires explicit calibration UI; no startup auto-center. Save profile only if full validation succeeds. Pitch-back commands positive pull, right stick commands positive right roll, twist-right positive yaw. Pedals/throttle have independent mappings and inversion.

Arbitration: explicit nonzero keyboard axis overrides the same axis from the assigned stick; other stick axes remain active. Capture source/timestamp in diagnostics. A held pause/reset button at connect must be consumed without firing an edge. Menu/focus-disabled inputs must be consumed rather than queued for replay. Discrete event identifiers prevent duplicate actions across retries.

Throttle takeover: on connect/reset/focus regain set PICKUP_PENDING and snapshot lever position. Arm after deliberate movement≥.03 full travel or crossing within.04 of current commanded power; keyboard throttle disarms lever pickup. Power never jumps solely because a device reappeared. Camera actions and GUI focus cannot be assigned to flight axes accidentally without a displayed binding conflict.

## AC-FDM: integration and calibration

State integrates at120Hz with actual elapsed simulation steps. Render delta does not change solver integration step. On wall lag >200 ms discard wall-clock catch-up debt, enter DEGRADED_PAUSED with a timing-overrun reason, and require explicit retry/resume after readiness is restored; do not take a giant physics step. A persisted scenario records the actual policy. Stop on nonfinite solver state before updating actor or instruments.

Model package: aircraft identifier, exact aerodynamic/propulsion/control-law revision, geometry, empty mass, tank/payload locations, inertia tensor, CG envelope, valid Mach/alpha/beta/altitude/configuration ranges and sources. Validate inertia positive definiteness and total mass=sum components. Fuel burn changes tank mass and inertia. Unknown coefficients or envelope are explicitly TBR, not assumed realistic.

Aerodynamic forces use measured actuator positions and air-relative state. Actuator targets pass travel/rate/pressure/lock constraints; UI demand is not a surface angle. Symmetric flaperon lift/drag depends on physical symmetric deflection; differential commands cannot add signed negative symmetric drag. Flight-control augmentation must be named and tested separately from bare airframe derivatives.

Initialization: cold/running parking, runway, airborne trim or approach preset. Resolve actual surface and load configuration before engine/FDM startup. Airborne trim records convergence residual and solved power/trim; failure leaves paused with explanation. A runway reset must not place the CG at bare-earth height or rely on a hard-coded universal gear offset.

Calibration campaign: at least three speeds, three altitudes and two mass/CG conditions within the declared supported envelope. Record force/moment residuals, fuel rate, trim controls, acceleration and control pulse responses. Acceptance errors are per-source/configuration TBR; do not treat±5% as universal when the reference configuration differs. Regression cases may retain current numerical outputs, but that establishes stability, not aircraft fidelity.

## AC-SYSTEMS: causal subsystem model

| Subsystem | States and inputs | Outputs/dependencies | Abnormal behavior |
|---|---|---|---|
| Engine | OFF,CRANKING,LIGHTOFF,IDLE,RUNNING,FAILED; starter/fuel/ignition/power | Spool,thrust,temperatures,fuel/electric load,alerts | Starter timeout,starvation,flameout/overtemperature only with source-defined thresholds |
| Fuel | Tank masses,valves,pumps,crossfeed | Delivery pressure,CG,burn,balance | Empty selected tank can starve engine; no negative mass; refuel explicit service event |
| Electrical | Battery charge,buses,generator,breakers | Powered consumers,load and voltage | Isolated bus failure affects only downstream consumers; recovery doesn't silently clear latched faults |
| Hydraulics | Pressure sources,reservoirs,leaks,actuator loads | Gear/brake/control rates | Pressure loss reduces capability; alternate mechanism only if configured |
| Environmental | Cabin state,oxygen,heater/defog,anti-ice | Instrument/window/system indications | Declare unsupported physiology/icing instead of decorative switches implying physics |
| Fault manager | Scenario seed,injection event,reset/repair | Timestamped faults and effects | Fault identifiers survive recording/replay; repair is explicit and versioned |

One system owns each state variable. Consumer instruments receive power/validity with the reading. Electrical switching does not directly overwrite flight pose. Buttons and checklists use the same commands as hardware/script input. Autostart must report the sequence it performs; it is not proof that a manual cold start exists.

Fault coverage: selected engine failure, fuel starvation, generator/battery isolation, pressure loss, pitot/static sensor invalidity, stuck actuator. Each fixture defines source configuration, trigger condition, expected dependent effects, recovery procedure and timeout. Aircraft-specific temperatures, starter times, bus voltages and pressure thresholds remain TBR until sourced; these block claiming AC-SYSTEMS fidelity.

## Pilot gear and flap keys —18December2026

User-selected keys: G toggles landing gear. F cycles manual trailing-edge flap targets0/25/50/75/100%/0; explicit Shift+F retracts one detent and clamps at0. Joystick3/4 extend/retract without wrapping. B speed brake is independent. Menu focus blocks these actuator commands. Reset returns to automatic trailing-edge scheduling; leading-edge scheduling remains automatic. The optional manual TEF mode is a simulator assistance setting, not a production F16 switch replica. Existing250KIAS extension inhibition and rate-limited actuator remain; UI distinguishes command from actual TEF degrees.
