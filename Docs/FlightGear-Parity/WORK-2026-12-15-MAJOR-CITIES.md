# Major cities: six Northeast states and Quebec

User explicitly extends major-city rendering to all previously named states (MA,NY,VT,CT,RI,NH) plus province QC, superseding prior Canada-out-of-scope notes for city scenery. Preserve Boston hub/current buildings, terrain, matte snow, route gates, unlimited fuel, calibrated joystick/VR/pause/free-cursor contracts.

City inventory: source geographic populated-place catalog and state/province membership; include all major regional population centers, capitals and principal smaller VT/NH/QC regional centers. Publish exact city/urban-envelope inventory before claiming coverage. Overlapping urban downloads deduplicate by source feature IDs. Use Overture open buildings, retain mapped footprints/holes and measured heights when present; explicit bounded class/level-derived estimates when absent. Native binary tiles in projected double-authority world; no random city grid or fake photogrammetry. Original palette/facade materials; terrain follows measured elevation where available.

Offline streamed geometry: prepare immutable tile buffers off thread, bounded warm scene commits and atomic publish; stable distance tiers retain skyline towers farther than small houses. No per-building actor/pointlight/collision. Preserve courtyards and islands and document omissions. Boston legacy-city overlap must not double buildings. All runtime city data local. ODbL data attribution and derived database supplied separately from original game code.

Supporting ground: CT/RI city terrain and Quebec urban/airport areas need real source elevation/water; never place a city on invented zero ground. Canadian datum must be explicit, not relabeled NAVD88. Acquire city-support terrain rather than imply full Quebec province terrain coverage. Coordinate chart authority stays WGS84 ellipsoidal AEQD, with exact source vertical datum/uncertainty disclosed; full geoid harmonization remains open if unavailable.

Acceptance: catalog jurisdiction and download/source hashes, valid footprints/triangulation holes/height provenance, deterministic dedup and tile budgets; actual cooked metro views across every jurisdiction including NYC/Montreal/QuebecCity; runtime input/route/snow/fuel regressions; dense moving-play streaming frame measurements. No completeness flag for unacquired catalog cities. Preserve rollback/settings; do not claim MSFS photogrammetry, exact every facade or full FlightGear parity.

Packaged moving NYC test exposed render-thread material lifetime crash (InvalidateUniformExpressionCache). Active tile materials were raw references in an unreflected map; unused palette entries could be collected. Corrected Active to reflected USTRUCT/UPROPERTY references. Failure preserved in Flight-NewYork/runtime.log; acceptance remains pending.

Completed package acceptance and promotion. Relative archive path was additionally found to leave stale executable at intended candidate path; Build-Unreal.ps1 now resolves archive to absolute project path. Fresh staged executable hash was verified before all accepted runs.

257centers,6493tiles,6,804,639parts,461supplemental ground tiles,535cartographic ground tiles;8955staged city files verified.33native tests/0warnings;8transport checks;7jurisdiction compiled-solver resets and legacy coordinate modes;unlimited-fuel regression;menu257choices and safe paused solver-acknowledged travel passed. Eight actual cooked city views manually inspected: Boston,NewYork,Burlington,ManchesterNH,Hartford,Providence,Montreal,QuebecCity. Captures show coherent mapped layouts, generic original facades/roofs, retained Boston detail and measured source terrain. Cold-start image reports retain warmup stalls; do not use those as moving-flight performance acceptance.

NewYork: 14766.5m actual unpaused flight, median17.71ms,p9519.87ms,max31.91ms,zero>50ms after10s warmup.
Montreal: 14766.8m actual unpaused flight, median16.92ms,p9519.48ms,max32.24ms,zero>50ms after10s warmup.
Boston: 9876.9m actual unpaused flight, median20.64ms,p9523.13ms,max34.83ms,zero>50ms after10s warmup.

Promoted WindowsBuild-VR-Candidate; rollback WindowsBuild-VR-Previous-Cities-20261215. Calibration/session/GameUserSettings hashes preserved. Game left closed. Evidence release.json includes exact executable,backend,index,image hashes and known limits. No fresh physical headset/joystick-deflection test or complete parity claim.
