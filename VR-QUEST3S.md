# Quest 3S over wired USB Link

This is the Windows PC-VR path, not an Android/standalone installation. The PC runs flight physics and stereo rendering. Keep all folders beside Flightline.exe.

1. Connect Quest 3S with a data-capable USB cable and open wired Quest Link in the headset. Run the Meta PC app's USB connection test; a charging connection alone is insufficient.
2. Select Meta as the active OpenXR runtime in the Meta PC app if it is not already selected. The simulator does not change that global setting. SteamVR is not needed for the primary path.
3. Run **Launch-Quest3S.cmd**. Alternatively, use **Quest USB VR (F10)** in the simulator. Start Link before launching; if the engine could not discover a headset at startup, restart with the launcher after Link is ready.
4. Wear the headset seated, facing forward. **Space**, **C/Home**, joystick **button 5**, or the VR menu's Recenter action aligns the seated view. The menu also adjusts seat height.
5. Use the joystick hat up/down to choose a menu row; left/right adjusts the selected weather/seat field. **Button 2** selects. **Button 6**, **F2** or **Esc** opens/closes the menu. Keyboard arrows and Enter also navigate/select.
6. Prepare a mission, then explicitly select **Fly** or press **P/button 2** after closing the menu. Menu close never resumes; P is the explicit keyboard command to close the VR menu and resume when ready. Space is recenter in VR and never applies wheel brakes; desktop Space remains brakes. Trigger/Ctrl remains the gun; release it after pause/reset before firing again. Joystick axis calibration, F9 centering and throttle pickup remain unchanged.

The headset controls head position/orientation only. It never steers. M/mouse look, I/J/K/L, Q/A and desktop lean do not modify the VR optical view. The existing cockpit HUD is a physical stereo surface with approximate collimation; radar remains on the left display. Target diamonds and lead cues are world geometry in VR rather than desktop overlays.

Tracking/focus loss or headset/Link disconnect pauses flight and clears trigger authority. Restore Link/tracking, close menus, and explicitly Fly. If session recovery fails, return to desktop with **F10** and restart the VR launcher. No automatic wireless fallback is used. Press F10 or run **Launch-Desktop.cmd** for the original desktop view/controls.

Audio follows the Windows output selected for the game; select the Quest Link endpoint in Windows/Meta settings if sound remains on the laptop. VR menu mute/unmute is available. Automatic endpoint selection, USB bitrate/refresh control and headset certification must not be inferred from this initial integration.

The VR graphics profile uses 75% primary rendering and 85% XR target scale in the balanced profile, disables Lumen indirect lighting/reflections and hardware ray tracing, reduces shadow/foliage and TSR history cost, and removes motion blur. Balanced adds higher-quality TSR history, filtered instrument/HUD mipmaps and less jittery cloud upsampling; the VR menu can cycle Performance/Balanced/Sharper profiles. Leaving VR restores the previously observed values and their priorities. Resolution, refresh rate, ASW, encode/decode latency and binocular clarity require actual-headset validation. The app does not force a vendor bitrate or refresh rate. Desktop performance does not establish headset frame delivery.

Diagnostics: `-vr -FlightlineVRPanelValidation -FlightlineVRValidationSeconds=60` renders the real menu texture, observes runtime/session/head poses, writes `Saved/Validation/unreal-vr-session.json` and exits after the chosen interval (15–3600 seconds). It does not drive the aircraft, fake tracking, verify the USB cable, or certify comfort. Its mirror screenshot is not a both-eye capture. Do not use the desktop live-flight benchmark to claim a VR pass.

VR stutter revision: balanced uses 100% TSR history, bounded cloud rays and no desktop VSync/frame cap. HUD/menu textures redraw only when needed; road and vegetation commits are spread over more frames. Sharper increases resolution and cloud cost. Physical VR performance still requires active-headset measurements.

15 December: VR starts in Performance (65% primary/80% XR target) for additional downtown GPU headroom. Graphics can be cycled in the headset menu to Balanced (75/85) or Sharper. Unused ray tracing is disabled only during VR and restored for desktop. Stable water trades reflection detail for comfort. This is not DLSS; TSR remains active. Headset acceptance of this revision remains pending.
