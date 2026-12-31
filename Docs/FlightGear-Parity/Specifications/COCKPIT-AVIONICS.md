# Cockpit, navigation and guidance

Refines COCKPIT-01..10,AVIONICS-01..08,AUTOPILOT-01..08. Interfaces: ICD-01..06. Visual reconstruction and functional avionics are separate acceptance subjects.

## CA-GEOMETRY: reference and view envelope

Select a single documented F-16 variant/layout before modeling further. Maintain a reference board with source URL/date/rights and visible variant differences. CURRENT art mixes an F-16C-inspired layout with public model configuration; exact aircraft match remains unresolved. Do not infer hidden geometry from one lens-distorted photograph.

Dimension pilot eye relative to seat/CG, panel width/height, canopy silhouette, ICP/DED/MFD locations, sill height and control reach. Use shared layout coordinates for rendered faces, bezels, buttons and click targets. Reference comparison uses matched FOV/camera pose and landmarks, not an arbitrary screenshot zoom. Proposed landmark registration error≤3% panel width for visible features after perspective fit; final numeric fit is TBR pending scaled reference.

Legal view envelope: yaw±165°, pitch[-75,+85]°, leanX±18cm,Y±22cm,Z±12cm; FOV40..105° initially85°. These CURRENT ranges must be checked against actual cabin surfaces; reduce only with recorded collision/ergonomic rationale. Continuous opaque tub/firewall/sills/rear bulkhead must not reveal terrain at legal extremes. Geometry clearance at the near plane must be checked with real meshes, not inflated walls that conceal controls.

Rounded surfaces use authored fillets and consistent smooth normals; preserve real hard instrument-panel breaks. No arbitrary subdivision of flat structural features. Check clockwise Unreal winding, orthogonal tangents, texture density, UV bounds and cooked instanced-material usage. Avoid duplicate coplanar glass/atlas/face surfaces and nonuniform-parent distortion.

## CA-DISPLAY: presentation and interaction

Each instrument binds signal,unit,range,power/validity/failure source,filter and visual mapping. Test zero/mid/max/overrange and invalid readings. Altimeter multi-hand gearing, heading wrap, speed units, N2 versus RPM and fuel mass versus volume are explicitly defined per instrument. Invalid data uses the aircraft's flag/blanking behavior; a decorative screen never fabricates a nav solution.

Cockpit controls have stable control_id,action_id,hit volume,animation state and tooltip. Click/drag/wheel routes through action interface; feedback within100ms normal load. Drag capture ends on focus loss/escape. Hotspot overlay distinguishes implemented controls from decorative hardware. Mode switch cannot trap the mouse or restart flight. Keypad legends and OSBs remain legible at normal pilot view; pixel target TBR based on final monitor/FOV, not guaranteed by4K atlas size.

Sun/lighting tests: same cockpit pose with direct/edge/away solar azimuth and day/night. Glare should follow real sun/view/roughness; no permanently opaque glow. HUD is aircraft-fixed, directionally independent of head; optical collimation is a separate unimplemented fidelity requirement. Glass transmission must preserve outside target visibility. Lighting changes must not hide whole control groups under artificial exposure. Interior fill may approximate bounced sky but must be limited to cabin and documented.

## CA-NAV: receivers and route manager

Database records: stable station/fix/airport ID,type,lat/lon/elevation+datum,frequency/channel,service characteristics,magnetic reference,valid cycle and provenance. Unknown/stale cycle is visibly labeled. Tuning valid frequency does not alone imply signal reception; apply service availability/range and power. Ident,active/standby swap and volume have distinct states.

Geometry fixtures use great-circle/appropriate geodesic true bearing and source variation. VOR OBS/CDI/TO-FROM,ADF relative bearing,DME slant distance,ILS runway/course/glideslope and GPS cross-track/along-track distances must be tested independently. Singular cases—overstation,zero distance,missing facility,invalid receiver—produce defined flags rather than NaN. Receiver capture/sensitivity/interference models are TBR by capability; do not simulate a valid ILS outside declared coverage just because geometry exists.

Route states: EMPTY,EDITING,VALIDATED,ACTIVE,SUSPENDED,COMPLETE. Validate each leg ID and nav cycle. Direct-to creates explicit temporary leg; discontinuity requires pilot confirmation. Sequence only after defined waypoint-passage criteria; planned altitude is not automatic clearance or autopilot command. Save route with source-cycle IDs; missing fixes on load suspend the route. ETA uses actual groundspeed with a low-speed unavailable state, not division by zero.

## CA-GUIDANCE: control authority and modes

Autothrottle, where supported, shall have OFF/ARMED/ACTIVE/FAULT states, indicate commanded speed and IAS/Mach reference, and command bounded propulsion rather than speed directly. Use measured thrust/spool feedback; engine limits and manual override take precedence. Reject an unavailable speed sensor, define low-speed/saturation annunciation, and disconnect visibly on power loss. Reference changes between IAS and Mach must be bumpless within the approved envelope. D-004 must supply aircraft-specific gains, limits and override thresholds. Test speed steps, climb/descent energy changes, saturation recovery and engine failure separately from attitude hold.

Separate generic assistance from aircraft-specific AP/FD/autothrottle. Mode set: OFF,ATTITUDE,HEADING,ALTITUDE,VERTICAL_SPEED,NAV,APPROACH where supported. Arming and capture flags are per lateral/vertical channel; indicate active,armed,disconnected and degraded. Transitions require valid sensors/power and supported aircraft capability.

Controller outputs normalized actions, never pose/velocity. Setpoint wrap/limits,integrator clamping,rate limits and manual override thresholds are configuration-owned. TBR gain schedules and capture tolerances must be identified before claiming realistic aircraft AP. Proposed synthetic hold checks: heading±2°, altitude±100ft after a declared settling window in calm nonsaturated conditions; flight-test accuracy still requires compatible reference data.

Pilot disconnect immediately removes AP command authority at next simulation tick. Manual input override policy and threshold are visible/configurable with a default documented by aircraft profile. Sensor/nav loss leads to annunciated reversion or disconnect, not hidden level-flight authority. Terrain-follow assist, if implemented, is labeled separately and cannot override pilot control without its selected mode. Aggressive target steps and sustained saturation must not accumulate an integrator that commands dangerous reversal after recovery.
