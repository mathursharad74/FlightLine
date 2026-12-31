# Weather, flaps and flight-dynamics integration

## What drives the airplane

The portable JSBSim 1.3.1 C++ solver integrates the aircraft. Unreal provides controls, graphics, sound and camera movement. Wind and turbulence enter the actual atmospheric velocity field used by the solver; they are not camera shake or fabricated aircraft movement. Runtime is offline, with solver IPC bound to loopback only.

The aircraft remains the calibrated **stock 145 hp Cessna 170B approximation**, with classic C172-inspired cockpit visuals. The aerodynamic derivatives, manual-flap timing and transient response have not been validated against complete 170B flight-test measurements. Good agreement with selected steady envelope points does not establish exact handling, spins, certification or training suitability.

## Pilot controls and JSON contract

Press **V** or the visible Weather button to open the weather panel. Opening it pauses flight, clears yoke/rudder inputs and releases the cursor. P cannot resume while the panel is open, and mouse look cannot capture the pointer there. Close the panel, then press P to resume. Clear, Rain, Snow and Storm buttons select simulated presets; they do not download live conditions.

| JSON field | UI / backend range | Meaning |
|---|---|---|
| `wind_speed_kts` | 0–50 knots | Steady horizontal wind magnitude |
| `wind_from_deg` | UI 0–359; backend 0–360, normalized | Direction **FROM**, clockwise from true north |
| `gust_kts` | 0–30 knots | Additional gust magnitude above steady wind |
| `turbulence_norm` | 0–1 | Dryden turbulence intensity control |
| `temp_c` | −40 to 45 °C | Sea-level temperature setting, not necessarily outside temperature at aircraft altitude |
| `qnh_hpa` | 850–1100 hPa | Sea-level pressure setting |
| `rain_norm` | 0–1 | Visual/audio precipitation; not an aerodynamic icing/wet-braking model |
| `snow_norm` | 0–1 | Visual snow; not accumulating mass or changing wing coefficients |
| `cloud_norm` | 0–1 | Current visual haze/overcast-color proxy; not independently verified meteorological cloud coverage |
| `visibility_km` | UI 0.25–50 km | Visual fog/haze setting; it is not a measured meteorological visibility simulation |
| `terrain_elevation_m` | Backend −100 to 3000 m | Numeric terrain height supplied by the caller for ground contact |

The six atmospheric fields are written on both reset and recurring control messages. The backend keeps them across resets unless explicitly replaced. Values are checked for finiteness and clamped to supported bounds; NaN/infinity produce an error rather than poisoning the dynamics. Visual-only fields are sent alongside these but are not advertised as aerodynamic weather effects.

## Coordinate and unit conventions

Meteorological direction describes where wind originates. Solver NED flow is therefore `north = -speed*cos(from)`, `east = -speed*sin(from)`, `down = 0`. Knots convert to feet/second for JSBSim properties. Thus 270° FROM produces positive eastbound flow.

The solver transport position uses east/up/south meters: `x=east`, `y=height`, `z=south`. **Unreal actor X is north, Y is east, Z is up**, in centimeters: `FVector(-z,x,y)*100`. The elevation sampler's public arguments remain `(EastM,NorthM)`. Do not confuse that sampler argument order with actor axes. Existing precipitation flow `FVector(-cos(from),-sin(from),0)` is correct for Unreal's north/east actor ordering.

Temperature bias uses `atmosphere/delta-T` in Rankine: `(temp_c−15)*1.8`. The standard atmosphere lapse remains active, so outside temperature decreases with altitude. Pressure uses `atmosphere/P-sl-psf`, converting hPa to pascals and then pounds/ft². These properties affect density and the actual aerodynamic/engine calculations. Density telemetry is the last integrated atmosphere state; changing settings while paused does not advance the aircraft just to recompute it.

## Gusts and turbulence

Gusts use JSBSim's cosine-gust implementation in local NED frame 3, aligned with the selected wind direction. A pulse starts at 5 simulated seconds, then every 20 simulated seconds: 2-second rise, 2-second hold, 3-second fade. Pausing stops simulation time and the gust profile. This is a deliberately reproducible test/weather pattern, not a forecast or terrain-resolved atmospheric flow model.

Turbulence uses **type 4, Tustin implementation of the Dryden spectrum**, as established by the actual v1.3.1 enum and local compiled property catalog. The official source's nearby prose contains an inconsistent enum-number description; the tested enum is authoritative. Intensity maps to 20-ft AGL wind magnitude and severity, with zero disabling turbulence. Atmosphere random seed 170145 provides reproducible sampled traces. The normalized slider is an artistic intensity mapping over a physical stochastic model, not a standardized aviation turbulence category.

Initialization temporarily disables stochastic turbulence before initial conditions and trim; enabling it at zero initial airspeed can produce invalid filter state. Steady trim is established in calm initial conditions, then the selected mean wind is added to ground velocity and restored to the atmosphere. This preserves initial airspeed and correct wind drift. The additional initialization can cause a brief approximately 1-knot engine/spin-up transient; instantaneous perfect equilibrium under every wind setting is not claimed.

## Flaps

F advances, and Shift+F retracts, through **0°, 10°, 20°, 30°, 40°**. Normalized commands are 0, 0.25, 0.5, 0.75 and 1. The actual solver flap position is returned to the cockpit; the instrument does not merely display the requested key setting.

The existing model includes actuator motion, incremental lift, drag and pitching moment. A fixed-condition solver force sweep measured:

| Flap degrees | Incremental CL | Incremental CD | Incremental Cm |
|---|---:|---:|---:|
| 0 | 0 | 0 | 0 |
| 10 | 0.10 | 0.00595 | −0.03 |
| 20 | 0.22 | 0.01020 | −0.05 |
| 30 | 0.30 | 0.01530 | −0.06 |
| 40 | 0.36 | 0.06375 | −0.06 |

These are normalized outputs from the inherited approximation, not new measured aircraft coefficients. The 40° pitching-moment increment plateaus at the 30° table value; no unsupported coefficient was invented to make the sequence appear more detailed. Nominal actuator travel times are inherited 2/1/1/1-second intervals, **not validated manual Johnson-bar behavior**. Actual aircraft pilot effort, airspeed loads, flap structural limits and force feedback remain unmodeled.

## Precipitation, visibility and sound limitations

Current rain/snow are original procedural visual effects, with wind drift, windshield droplets and cabin rain noise. Mixed rain/snow is normalized by the renderer so their combined intensity does not exceed one. Fog/haze approximates reduced visibility. Cloud control presently changes the visual haze/color proxy; it does not prove correct cloud bases, convective dynamics or volumetric weather coverage.

No aerodynamic ice accretion, carburetor ice, wet-runway friction, water ingestion, accumulating snow, lightning/convective updraft physics or live METAR ingestion is implemented. The six atmospheric settings affect flight; precipitation remains visual/audio. Materials react to wetness only where they expose the corresponding parameters; aerial photographs are not automatically physically wet surfaces.

Aircraft engine/propeller/wind sound is original RPM/airspeed-driven synthesis, not an authentic O-300 recording. It fades with pause and stops with the pawn. A separate audio renderer test exports actual generated PCM for listening review.

## Terrain-height hook and current integration boundary

Backend reset `ic/terrain-elevation-ft` and runtime `position/terrain-elevation-asl-ft` accept `terrain_elevation_m`. Actual contact tests settle the taildragger above supplied 250 m terrain, and loopback tests verify runtime updates. This establishes the solver interface.

The Unreal caller must sample valid measured DEM height, send it and choose runway reset height above that surface. Missing DEM samples must not silently become zero. Backend-interface tests alone do **not** prove the packaged aircraft is already integrated with every rendered mountain or runway; confirm the final Pawn terrain callback and packaged flight before claiming this. DEM NAVD88 heights, inherited approximate horizontal coordinates, coarse grid spacing and flat local ground-contact treatment remain material limits.

## Validation evidence

- `FdmRuntime/weather-validation-results.json`: **48/48** actual compiled-solver checks. Cardinal wind vectors, initial airspeed, crosswind drift, head/tail ground speed, bounded gust timing, zero/nonzero turbulence, exact repeated seeded trace, density/temperature/pressure response, reset persistence, invalid settings, terrain contact and five-detent flap forces.
- `FdmRuntime/validation-results.json`: **28/28** existing aerodynamic/envelope regression checks.
- `FdmRuntime/transport-results.json`: **8/8** existing portable-process/reset/pause/sequence/shutdown checks.
- `Saved/Validation/weather-integration.json`: **35/35** independent real-process loopback JSON checks, using dedicated port 49027 and an unrelated Windows working directory. It verifies paused edits, reset persistence/idempotence, actual wind drift, density response, bounds, nonfinite rejection, unchanged settings after rejected input, visual-only precipitation separation, terrain transport and owned child shutdown.

`Tools/check_weather_integration.py` launches and stops only its own backend. It does not operate or terminate the running simulator. These process/source checks do not claim native weather-menu interaction, rendered precipitation quality, sustained graphics performance or aircraft authenticity; those need packaged visual and flight review.

## Primary references

- JSBSim v1.3.1 atmospheric wind/gust/turbulence source: https://github.com/JSBSim-Team/jsbsim/blob/v1.3.1/src/models/atmosphere/FGWinds.h
- JSBSim standard atmosphere source: https://github.com/JSBSim-Team/jsbsim/blob/v1.3.1/src/models/atmosphere/FGStandardAtmosphere.cpp
- Local compiled property catalog and checked-in `models/aircraft/c170b/c170b.xml` establish actual available property names and current aircraft coefficient behavior.
