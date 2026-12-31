# Cessna 170B source and calibration record

Research date: 6 October 2026. Target assumption: stock 1955 Cessna 170B landplane, Continental O-300-A, fixed-pitch McCauley propeller. The 1948 170 and 170A have different wings/flaps/tails; a 180 hp conversion is a different model target.

## Manufacturer and certification sources

1. [FAA TCDS A-799 Revision 55, 29 July 2015, hosted by Univair](https://dyzz9obi78pm5.cloudfront.net/app/image/id/615b6a2ce63f1d0c467b23dd/n/a-799-rev-55.pdf). Download: `work/c170-research/A799-rev55.pdf`. SHA256 `c9b8b514e1c0779a28f348d112743b19cd145f01ddcce182ba4ff69dda4b2b6a`.
   - Printed pages 5–6: 170B landplane maximum 2200 lb normal / 1900 lb utility; engine 145 hp at 2700 RPM. Speeds are true indicated MPH: maneuvering 115, structural cruise 140, never exceed 160, flaps extended 100.
   - Page 3, inherited by 170B page 5: normal CG +40.8 to +46.4 inches at 2200 lb, forward boundary +36.4 at 1733 lb or below, linear interpolation. Page 6: datum front firewall face, 42 US gallons total / 37 usable, fuel station +48 inches.
   - Page 6: flap 0/10/20/30/40 degrees; early serials were delivered without the 10-degree notch. Ailerons 20 up / 14 down, elevators 26 up / 20 down, rudder 16 either side, trim 12 up / 25 down. Page 7: McCauley 1A170 diameter 74.5–76 inches, landplane static RPM 2230–2330. Page 10 permits O-300-A with same limits.
   - Older Rev51 incorrectly says early aircraft lacked the 20-degree notch. Use Rev55 and the manual difference table.

2. Cessna Aircraft Company **170 Owner's Manual, 52, 53, 54 and 55 Models**, scanned public reference on [Heritage Air flight school](https://heritageairllc.com/poh-files), independently matched on [Love2av8](https://love2av8.com/cessna-170b). [Direct PDF](https://img1.wsimg.com/blobby/go/75e7e9a7-c6c3-4b63-8b7d-6a130b9bd023/downloads/d3ffe0e8-745b-4208-82a9-19b9a7291c08/Cessna%20170B%20POH.pdf?ver=1780938214980). Download: `work/c170-research/170B-POH-heritage.pdf`; both copies SHA256 `b86453bad479b01238d348383786f7d48d636ff358d6ea5374f1deb2555bdcb4`. 76 scanned pages, no usable text layer. Relevant pages were rendered and visually read.

| Manual printed page (PDF page) | Calibration/reference data |
|---|---|
| Difference table (4) | 1955 O-300-A; 1952–54 C145-2; 1955 includes 10-degree flap notch |
| Figure 1 (6) | Vintage instrument panel reference and labels; two control wheels, central engine controls |
| 26 (32) | Steerable tailwheel remains engaged through 16 degrees each side; then swivels |
| 27 (33) | Normal climb 85–78 MPH IAS from sea level to 7000 ft; short-field 20-degree flap climb at 62 MPH IAS |
| 28 (34) | Power-off stall IAS MPH: flap 0/10/20/40: 58/56/54/52 at zero bank. Full gross, forward CG. Stall warning begins 3–5 MPH before stall. Full-flap extreme slips can cause sudden nose-down pitch |
| 37 (43) | 2200 lb, McCauley, full throttle, zero wind, hard level runway. At sea level 60 F: climb 690 ft/min at 89 MPH TIAS; takeoff over 50 ft 1820 ft flap-up / 1625 ft flap20; landing over50 ft 1145 ft flap40, approach67 MPH TIAS. Ground rolls approximate 40% / 38% / 40% of respective distances |
| 40 (46) | Lean cruise, McCauley7653, standard atmosphere, 2200lb. Sea-level 2300/2400/2500 RPM: 115/121/126 MPH TAS, 88/100/112 bhp, 7.7/8.8/9.8 USgal/hour. At5000ft2500RPM:121MPH TAS,91bhp,7.9gal/hour |

3. Original [1952 Cessna sales brochure scan, specification back panel](https://www.damowry.com/images/projc170/1952salesbrochure-back.jpg), [scan provenance](https://www.damowry.com/projc170-inprint1.html). Local `work/c170-research/brochure-back.jpg`. Manufacturer gives span36ft, length25ft, height6ft7in, wing area175sqft, empty1205lb. Secondary compilations disagree on wing area (174 or176.4); this model should explicitly record its selected definition rather than claim all sources agree. Brochure dimensions are rounded.

## FlightGear / dynamics engine

[FlightGear's FDM documentation](https://wiki.flightgear.org/Flight_Dynamics_Model) describes JSBSim and YASim. [JSBSim primary project](https://jsbsim-team.github.io/jsbsim/) describes the C++ six-degree-of-freedom framework and automated batch operation. [Official source](https://github.com/JSBSim-Team/jsbsim) contains c172p/r/x examples. Repository inventory and targeted FlightGear searches did not locate a stock C170 aircraft model; this is a search result, not proof none exists. A C172 XML adapted to these C170 targets remains a calibrated engineering approximation. Copying C172 stability derivatives does not establish C170 transient handling, stall asymmetry, tailwheel handling, spin behavior, or control forces.

## Validation meaning and missing evidence

Additional research checked: [NASA CR-2315, Motorless Flight Research 1972 (1973)](https://ntrs.nasa.gov/api/citations/19740001939/downloads/19740001939.pdf), downloaded `work/c170-research/NASA-19740001939.pdf`. William E. Brown's paper on printed614–632 (PDF626–644) compares drag estimation with sailplane flight tests. Figure5 printed621/PDF633 specifically plots standard and smoothed NACA2412 Cessna170B section drag against Reynolds number, citing A.A.Backstrom's *Some Considerations in the Design of Light Airplane Wings*. This supports using Reynolds-dependent airfoil drag rather than claiming a universal constant; it is not a complete C170 whole-aircraft aerodynamic or stability dataset. The paper's conclusion stresses comparison with test measurements. No C170 measured transient derivatives or inertias were identified in this research.

Use power-off stall tests with actual mass/CG and IAS conversion; use manufacturer climb/cruise environmental conditions; separate IAS, calibrated/true-indicated speed and TAS. Keyboard command rates are an input adaptation, not measured yoke force. Match steady targets across altitude, flap and load rather than tuning one convenient state. Numerical convergence, control signs, deterministic runs and reference-performance matches are necessary checks, but they cannot establish that it handles **exactly** like a real aircraft. That claim requires airframe-specific inertia, aerodynamic derivatives and instrumented flight-test response data, plus C170 pilot evaluation. These were not obtained from the sources above.

## Reference rights

FAA TCDS is government certification data. Manufacturer manuals and brochure scans were downloaded from public reference pages for research; no permission to redistribute their complete scans or photographs was established. Keep originals in `work/` and create original cockpit geometry, gauge artwork and textures informed by their factual layout. Do not package copied manual images as game textures. The vintage cockpit varies with year and later avionics modifications; a generic modern six-pack is not an exact factory1955 panel.
