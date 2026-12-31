# Flightline Unreal Windows prototype

**Authoring source repository:** current project status and continuation instructions are in [START-HERE](Docs/FlightGear-Parity/START-HERE.md). See the [GitHub source scope](Docs/FlightGear-Parity/Specifications/GITHUB-SOURCE.md) and [gamePC development workflow](Docs/FlightGear-Parity/Specifications/GAMEPC-DEVELOPMENT.md). Generated Windows builds, personal settings and bulk scenery archives are separate from this repository. The dated notes below retain development history; use STATUS.json for the current accepted build and known limits.

**Mission menu:** Press **F2** to choose guns-only intercept, Boston free flight, or Logan runway practice. Choose Clear/Rain/Snow/Storm, click **Prepare selected mission**, then **Fly/P** after the solver is ready. Preparing or closing a menu never resumes flight. The menu also has an Exit button. **Esc** closes a menu or releases mouse look and pauses.

After pausing, opening a menu or resetting, release the gun trigger/Ctrl before pressing it again to fire.

Mission choice, offline weather and zoom are saved locally in `Saved/Flightline/session-v1.json` on preparation, weather-menu close and normal exit. The last file is retained as `.previous`. Invalid or unsupported files fall back to defaults with a visible explanation; they are not overwritten on exit unless you explicitly save a new mission. Automated fixtures do not load or overwrite player preferences. This is a preferences file, not an in-flight save/replay. Current scenery remains Boston plus the existing Massachusetts pack; the other five target states are not yet installed.

**Current expansion objective:** See [FlightGear parity and six-state requirements](Docs/FlightGear-Parity/START-HERE.md). This is an open implementation baseline; the existing package does not meet every new requirement.

**Credits:** Click **Credits (F1)** to see acknowledgments. Close the panel and press **P** to resume. To add a contributor or source, edit `CREDITS.txt` in the project root and rebuild with `Build-Unreal.ps1 -Package`; the game and the text file beside the launcher use that same source.

**Dogfight mode:** Starts paused with one nearby F-16. **Tab** locks the contact, **P** resumes, **Ctrl** or joystick trigger fires, **F5** restarts, and **F6** returns to free flight. See [DOGFIGHT.md](DOGFIGHT.md), [F-16 cockpit references](F16-COCKPIT-REFERENCES.md) and [F-16 dynamics audit](F16-DYNAMICS.md).

**Current aircraft: fighter jet (10 November 2026).** The default Windows build uses F-16-inspired dynamics, cockpit, HUD and turbine audio. See [FIGHTER.md](FIGHTER.md) for current controls and fidelity limits. The Cessna aircraft descriptions below are historical. Gear is **G** and speed brake is **B**; **F** cycles trailing-edge flap detents, **Shift+F** retracts one step, and joystick **3/4** extend/retract flaps. Flaps and speed brake are independent. Leading-edge flaps stay automatic; see FIGHTER.md for manual trailing-edge assistance and the250KIAS extension limit.

Joystick support updated 10 November 2026; see JOYSTICK.md. Graphics validation below dates from 26 October 2026. Current Windows package and five graphics fixtures completed successfully; see VALIDATION.md for test scope and fidelity limitations. Unreal 5.8.3 Windows Development build: WindowsBuild/Flightline.exe. Keep the Engine and Flightline folders beside it. Unreal Editor is not required to play.

Starts paused above Logan. P resumes. The mouse cursor stays free by default. Hold I/K to look up/down and J/L to look left/right; release a key to stop turning and keep that view. C/Home recenters. Press M to toggle mouse/touchpad look without holding a button; press M again to free the cursor. Esc frees it and pauses. Right-mouse look remains optional. Esc frees the cursor and pauses. The upper-left Exit button closes the game.

V opens the offline weather menu and pauses flight. Close it, then press P to resume. Wind, gusts, turbulence, rain, snow, clouds, visibility, temperature and pressure are adjustable. Precipitation is visual/audio; icing and contaminated-runway physics are not implemented. Clouds and precipitation render in the packaged game; snowfall is still sparse and weather effects remain artistic approximations.

Q zooms in; A zooms out. Matching on-screen buttons change zoom by five degrees. Mouse wheel also zooms. View range is 40–105 degrees, initially 85. C/Home recenters the view. Shift+wheel leans; Page Up/Down adjusts eye height; Numpad 4/6/8/2 moves the view.

Arrows control the yoke (Down pitches up); W/S throttle; Z/X rudder left/right; Space brakes; F/Shift+F flaps; brackets trim. R resets airborne; T resets on runway. Losing focus pauses flight. A is now reserved for zoom; rudder has moved to Z/X.

The classic analog cockpit is based on Cessna 172 photographs, with a continuous arched panel and padded glare shield, molded pillar vents, contoured rounded side-window frames with rubber seals and recessed glazing, a denser six-pack/navigation layout, physical radio knobs and breaker rows, sculpted curved yoke hubs/grips, a shorter lower fascia, a decorative glovebox, treaded pedals, shaped upholstered seats and shadowed panel lighting. Fine-grain matte dashboard and molded-plastic controls replace the coarse brown finish. The 4K live atlas is aligned through shared layout coordinates. A connected cabin shell supplies the floor, firewall, sidewalls, smoothly curved headliner and matching rear bulkhead. Rounded panel, padded dashboard, pedestal and door trim replace sharp box edges. Procedural tubes preserve control and pillar shapes; corrected normal/tangent bases reduce shading artifacts. Window panes and instrument lenses add subtle reflections. The 1 cm near clip setting keeps nearby cabin surfaces visible during head lean. It is a photo-referenced approximation, not an exact reconstruction of a specific aircraft. Radio/GPS displays and the compass housing are visual only; navigation indicators display OFF, and the flight clock shows elapsed simulation time; turn coordinator is an approximate bank cue. Flight dynamics remains the existing stock 145 hp Cessna 170B approximation. See C172-COCKPIT-REFERENCES.md and C170-SOURCES.md.

DirectX 12, SM6, Lumen, virtual shadow maps, Nanite city meshes and TSR; default 1920x1080 Epic quality. Boston includes aerial imagery, corrected building outlines and courtyards, Logan runways and airport props. Measured statewide terrain and resampled aerial imagery are now integrated, with explicit source gaps. Detailed terminal models and individual building facades remain incomplete.

Included portable Python/compiled JSBSim physics communicates exclusively through 127.0.0.1 UDP. No internet service or inbound LAN access is required. See FdmRuntime/README.md. Preserve third-party license and source notices when distributing.

See VALIDATION.md for checks. Source builds require Unreal 5.8, Visual Studio 2022 Build Tools and Windows SDK; run Build-Unreal.ps1 -Package. WindowsBuild is the current package; differently named build folders are older snapshots.

Detailed requirements, architecture, decisions, remaining milestones and a model continuation prompt are in [Docs/DevelopmentHandoff/START-HERE.md](Docs/DevelopmentHandoff/START-HERE.md). The reusable flightline-development skill and portable handoff archive accompany those documents. This handoff distinguishes verified current behavior from historical plans and unfinished fidelity work.










