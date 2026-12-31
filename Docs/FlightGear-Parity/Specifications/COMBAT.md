# Guns-only encounter specification

## CB-ENCOUNTER

TARGET: A default encounter shall contain one hostile F-16-shaped aircraft, one player, no missiles, no missile pylons presented as loaded weapons, and no other hostile spawns. Both aircraft configurations, mesh/material revisions, initial position, velocity, health and random seed shall be recorded in the scenario. The hostile shall be inside the radar's detection envelope at the first valid simulation state. An initial separation near 860 m is the existing scenario baseline; it is not a real combat doctrine or guaranteed visible pixel size.

Reset shall clear projectiles, damage, target selection, AI maneuver history and pending trigger events before publishing the new reset generation. A defeated enemy shall stop generating shots and damage events. Restarting an encounter requires a new encounter generation. One enemy must not be represented by multiple radar contacts when a render proxy streams or respawns.

AI shall obey the same declared aircraft speed, acceleration and turn limits as its configured model. It shall use observable relative position and velocity, not teleport or directly subtract health. TBR: validated F-16 variant, aerodynamic limits, sensor fidelity and AI skill envelope. Until resolved, label this a configurable game opponent rather than an exact F-16 combat model.

## CB-SENSORS

CURRENT baseline to preserve and revalidate: the heading-up radar depicts contacts through 360 degrees within 5 km slant range; this is a game awareness scope, not a faithful APG radar. Forward lock eligibility requires forward local X > 0, absolute azimuth <= 60 degrees, absolute elevation <= 35 degrees and slant range <= 5 km. Detection, lock eligibility and canopy visibility shall be separate predicates. Looking away shall not turn a detected aircraft into an absent contact.

For an on-screen contact, the canopy marker shall use the actual target's world position, amber when not locked and red when locked. Projection must use the current head camera, not aircraft forward direction. Behind-camera and outside-viewport targets shall not draw a misleading center-screen diamond. Display an edge cue if enabled, clearly distinct from the on-target marker. Contact age, identity, range and lock state shall update from the same accepted state snapshot. Loss and destruction shall clear the marker without leaving a stale diamond.

CURRENT range selection, distances in km, evaluated in this exact order: invalid/no contact -> 5; range < 0.83 or (current scale == 1 and range < 0.96) -> 1; otherwise range < 1.65 or (current scale <= 2 and range < 1.95) -> 2; otherwise -> 5. Comparisons are strict. Scope normalization shall use the displayed scale, and the range legend shall change in the same frame as contact placement. This hysteresis is a product choice, not a measured radar characteristic.

## CB-BALLISTICS

TARGET: A shot shall originate at a model-defined muzzle transform outside the canopy. Initial world velocity shall equal muzzle-relative velocity rotated into world coordinates plus aircraft world velocity at firing. Aircraft attitude changes after firing shall not steer existing rounds. Integrate gravity and air-relative drag using the weather snapshot and a fixed time step; record mass, drag model, atmospheric density and integration revision. Do not infer an authentic ballistic coefficient from a visually convenient tracer curve.

CURRENT representative baseline: muzzle speed 1,030 m/s, gravity 9.80665 m/s², ammunition 240, representative visible shot cadence 12 Hz, enemy hit damage 26, player hit damage 14, initial health 100. The visible cadence is a gameplay representation, not the real M61 firing rate. Source drag is simplified and requires a documented units conversion and ballistic validation before a real-world accuracy claim.

Collision shall sweep the projectile segment against the target's motion over the same interval, choose the earliest valid impact, and apply damage at most once per projectile ID. Reject self-hit during the muzzle clearance interval. Maximum lifetime and world boundary shall bound live projectiles; expired IDs must not be recycled inside the encounter. TBR: collision geometry, lifetime and physical drag parameters. A world obstacle hit shall terminate the round before a target behind it.

Tracers shall be depth-tested world geometry. They shall never be composed over the cockpit as a HUD line. Preserve the existing visibility baseline of at least 3 m travel before drawing, trail length at most 12.5 m, and omission of segments shorter than 0.6 m; test all head poses. Paused simulation freezes projectiles and firing cadence. Resuming with a trigger held through a pause shall require release/repress under the common input-edge policy.

## CB-ACCEPTANCE

Use V-COMBAT and V-PLAYER. Fire through the normal keyboard and joystick action path, not a damage injection. Verify finite ammunition, cadence, muzzle clearance, relative velocity inheritance, curved trajectories, collision ordering and four 26-point hits defeating a 100-health target. Capture front, side, rear and leaned views during firing against bright sky and terrain. Exercise scale boundaries from both directions, lock boundaries, off-screen projection, pause, defeat, reset and stale solver packets. The deterministic physics oracle and rendered capture are separate evidence artifacts. Passing either alone cannot close combat acceptance.
