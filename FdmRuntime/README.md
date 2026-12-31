# Cessna 170B flight dynamics backend

This is JSBSim 1.3.1's compiled C++ six degree of freedom solver, hosted by portable Python 3.12.10. Python exchanges control inputs and telemetry; it does not calculate aircraft aerodynamics. No system Python installation or FlightGear download is required.

Run `python/python.exe backend.py --port 49017`. A Godot UDP client connects to `127.0.0.1:49017`, sends JSON packets, and receives JSON telemetry at 120 Hz. Send a heartbeat while paused. The service exits after 20 seconds without client traffic; `{"action":"shutdown"}` exits immediately.

Controls: elevator positive pulls the nose up; aileron positive banks right; rudder positive yaws right; all three range -1..1. Throttle, flaps and brake range 0..1. Flaps 1 means 40 degrees. Trim uses the JSBSim elevator trim convention: more negative trims nose up. `paused` stops physics but keeps telemetry alive.

Reset example: `{"action":"reset","reset_id":3,"mode":"airborne","x":0,"y":600,"z":0,"heading":40,"ias":95,"paused":true}`. Heading is clockwise degrees from north, altitude is metres, IAS is knots. `mode:"runway"` initializes taildragger contacts. The aircraft is trimmed in all three axes when airborne. Adopt the returned `trim` and `throttle` before sending controls. Duplicate reset IDs are ignored, allowing UDP retries. `last_reset_id` acknowledges reset.

Position is local east/up/south in metres. Euler angles are radians suitable for Godot YXZ order: pitch is positive nose up, yaw is negative JSBSim clockwise heading, roll is negative JSBSim right bank. Linear velocity comes from the solver's NED flightpath; camera orientation does not move the aircraft. IAS/TAS are knots, groundspeed and vertical speed are metres/second. RPM, angle of attack and sideslip in degrees, fuel pounds/gallons, altitude feet, weight-on-wheels and stall-warning telemetry are included.

## Fidelity and calibration

The stock 145 hp, 2,200 lb 170B dimensions and selected performance targets come from original Cessna manuals and FAA type certificate A-799. The model is an explicit approximation derived from the GPL JSBSim C172x model. Its inertias, stability/control derivatives, propeller map, slipstream and poststall behavior are proxy data; they are not measured C170B flight-test derivatives. This cannot honestly be described as handling exactly like a particular real 170B.

Wing area is 175 square feet from the 1952 Cessna sales brochure. A duplicate additional CL-alpha lift function in the proxy model was removed so the tabulated lift curve controls the stall. Flap lift increments are calibrated to the original 58/56/54/52 mph zero-bank power-off IAS targets for 0/10/20/40 degrees. The current airspeed indicator assumes no position/calibration error. The 30-degree notch is interpolated, rather than independently measured. Tailwheel/mainwheel locations are dimensional approximations and the 8-degree resting attitude has been tested for stable contact.

Drag is scaled 0.85 and the piston model's indicated specific fuel consumption is 0.40 to obtain reasonable stock cruise power and climb. At approximately 121 mph TAS near sea level the model needs about 95 hp versus the manual's 100 hp; its fixed-pitch proxy propeller runs about 2,245 RPM versus the manual's 2,400 RPM. Fuel-flow and RPM accuracy need a proper McCauley propeller/Continental engine calibration; the instruments report actual simulated values. Do not infer engine fidelity from the 145 hp XML rating alone.

`python/python.exe validate_fdm.py` runs the actual C++ solver. The JSON results distinguish dynamic tests from quasi-static force-curve stall estimates. The test-pilot controller exists only in the validator, not the game. Trim rigging offsets are fixed initial aileron/rudder bias; they do not suppress maneuvering dynamics or act as an autopilot.

Included software: JSBSim LGPL v2.1; model derivative GPL as recorded in its source header; Python PSF license; NumPy BSD and bundled library notices. Model source XML and bridge source are shipped editable. JSBSim source for the wheel is available from https://github.com/JSBSim-Team/jsbsim/tree/v1.3.1 . See `lib/jsbsim/LICENSE.txt`, Python `LICENSE.txt`, NumPy's distribution license files, and `GPL-2.0.txt`.

Fuel quantity is total fuel (42 gallons at reset). The published 5-gallon unusable reserve is not separately enforced in tank pickup; the cockpit reports total simulated fuel.
