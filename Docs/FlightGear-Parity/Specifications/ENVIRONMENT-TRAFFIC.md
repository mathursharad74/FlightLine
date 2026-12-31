# Environment, audio, traffic and ATC

Refines WEATHER-01..10,TRAFFIC-01..08,AUDIO-01..05. Uses global clock,state lifecycle,surface and aircraft capability contracts.

## ET-WEATHER: coherent atmosphere

One weather snapshot owns pressure/temperature profile,wind layers,gust/turbulence seed,visibility,cloud layers,precipitation and surface condition. Changes are atomic generation swaps; interpolate physically continuous quantities over a declared transition (default5simseconds) except explicit instantaneous test presets. Pause freezes transitions. A weather menu may edit a pending snapshot while flight is paused; reopening displays the applied values.

Layer records include base/top altitude and datum,wind-FROM true degrees,speed,temperature/pressure basis and cloud type/density. Validate ordered layer heights,nonnegative speed,finite values and physically valid pressure/temperature. CURRENT UI bounds are wind0..50kt,gust0..30kt,turbulence0..1,temp−40..45°C,QNH850..1100hPa; extending them requires model validation. Rendering opacity is not cloud liquid water content unless a defined model connects them.

Use the same local wind for FDM and weather effects; precipitation apparent motion includes vehicle-relative velocity. Dryden or other named turbulence model records algorithm/version,seed,spatial/temporal parameters and altitude scaling. Same seed/scenario/time produces repeatable disturbances within declared numerical tolerance. Avoid re-seeding every frame or changing gust direction merely because the camera turns.

Rain/snow rendering: intensity drives bounded particle rate,canopy effects,audio and wetness. Roof/canopy occlusion prevents interior rain. Droplet streaks respond to airflow and surface orientation; no baked whole-screen rain texture when looking sideways. Precipitation changes visibility/cloud lighting consistently. Icing/accumulation/wet braking require independent aircraft/surface state models,source parameters and de/anti-ice commands; visual presets cannot be called physical simulation of these effects.

Sun/moon/location/time are georeferenced with UTC authoritative. Timezone is a display choice. Changing time/date updates sky and shadows without resetting FDM. Proposed sun-direction test≤0.5° versus an independent ephemeris at known UTC/location; exact ephemeris/source version TBR. Day/night transitions preserve exposure readability; lower sunlight must not silently change engine density.

Live weather is optional: request manually or explicitly enable schedule; annotate station/source age and interpolation. Timeout5s target; retain last valid offline snapshot and show stale status. Network outage never freezes local flight. No service credentials in scenario files.

## ET-AIRTRAFFIC: route/schedule lifecycle

Aircraft identity is stable across tile and render LOD. States: PARKED,READY,TAXI_OUT,HOLD_SHORT,TAKEOFF,CLIMB,CRUISE,DESCENT,APPROACH,LANDING,TAXI_IN,COMPLETE,FAILED. Every transition has actual position/speed/clearance guards; requested phase is not proof of arrival. Aircraft performance profile limits speed/turn/climb,gear/flap use and ground steering.

A seeded schedule chooses source airport,destination,aircraft,start time and route from available regional data. No route with unresolved waypoint/runway enters active traffic. AI may be simplified relative to player FDM but must report its performance envelope and avoid instantaneous turns or altitude jumps. Spawn outside direct view or explicitly as a scenario contact; despawn only after scenario completion/distance rules,not at arbitrary tile boundary.

Runway resource arbiter grants occupancy windows to arrivals/departures/crossing vehicles. If occupied,hold/go-around/replan rather than overlap. Proposed ground separation5m beyond hull bounds and airborne conflict envelope TBR; these are game safety distances,not asserted ATC minima. Traffic pausing uses sim clock; background asset preparation can continue without moving agents.

## ET-GROUND: roads and services

Road edge has stable ID,polyline,travel direction,lane count/width,speed cap,elevation level and allowed transitions. Reject unknown one-way direction/bridge deck instead of laying cars on bare-earth beneath an overpass. Vehicles integrate distance along continuous route,follow previous vehicle,stop at valid stop line and transition junction only with a right-of-way policy. Queue length and entity count are bounded; no agent duplication on cache handoff. Recovered routes retain vehicle station/history.

Ground services use airport reservations and exclusion areas. Airport buses/cars cannot cross active runway merely because a source road intersects it. Full traffic signals/intersections are a separate capability from currently moving road cars.

## ET-ATC: offline controller behavior

Conversation keyed by aircraft,facility,frequency and clearance generation. States support request→issued clearance→readback→acknowledged→executing→completed/amended/cancelled. Pilot UI choices and voice text invoke the same request. Taxi,hold-short,line-up,takeoff,approach,landing and go-around respond to actual traffic/runway state. Invalid/out-of-frequency request yields an explanation,not a silent valid clearance. Source airspace/procedure cycle and phraseology fidelity are TBR.

Text display is mandatory even when speech synthesis is unavailable. Radio volume/power/tuning controls audibility independently of ATC state. A request being played as audio does not imply the airplane is complying with it. Multiplayer/live ATC is separate opt-in infrastructure,not a substitute for offline state machine tests.

## ET-AUDIO: rendering and mix

Per-engine sound parameters are measured spool/power/state,not generic piston RPM applied to a turbine. Wind follows relative airspeed; cockpit/external mix follows camera location/occlusion. Engine startup/shutdown/gear/brake/warnings are triggered by real state transitions exactly once per event. Gun pulse comes from fired rounds,not merely a held trigger with empty ammo.

Audio callback consumes atomic/bounded snapshots,does not poll USB/read disk/block on scenery. Smooth gain/parameter changes; pause fades within50ms target,device recovery never resumes paused flight. Validate peak<0dBFS,finite samples,callback chunk continuity and no runaway clipping at invalid telemetry. Use separate engine/weather/radio/UI buses with saved levels. Spatial exterior Doppler and attenuation are distinct from interior nonspatial mix. Audio recordings require per-file provenance; original synthesis is labeled approximate rather than acoustically validated.
