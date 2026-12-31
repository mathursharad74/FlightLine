# Automatic scenery density

No extra setup is needed. The simulator measures frame-time headroom and adds mapped distant houses in stages, up to an approximately14km ring where capacity permits. It reduces optional detail under load and can recover after sustained spare capacity returns. Original nearby building detail remains; no invented town grids are added.

Small distant buildings use cheaper instanced shapes. Nearby mapped polygons and courtyards stay intact. Instance uploads remain bounded; resolution, textures, shadows and other saved graphics preferences are unchanged. The actual density varies with the view, location, loading and available hardware capacity. VR uses a conservative separate ceiling and resets its calibration on stereo changes.

Three paired100second moving desktop flights passed the declared5percent median/p95 and10percent p99 tolerances, with no frames over50ms after the first10seconds. This is measured desktop performance, not a universal zero-cost guarantee or a new physical Quest3S certification.

Boston: peak parts 93,863 -> 183,642; median 20.61 -> 20.77ms; p95 23.06 -> 23.27ms; max 34.59ms

NewYork: peak parts 222,938 -> 285,483; median 17.82 -> 17.97ms; p95 19.71 -> 19.98ms; max 25.05ms

4941935: peak parts 79,429 -> 126,961; median 21.38 -> 21.71ms; p95 23.99 -> 24.51ms; max 35.96ms

Full evidence: DENSITY-RELEASE.json and Saved/Validation/Density-20261216/release.json. Source scenery remains15,394,724mapped building parts; the change displays more of them economically. Generic facades, source omissions, distant simplified shapes and previous geographic limitations remain. Joystick calibration, session and graphics preferences are preserved. Previous build: WindowsBuild-VR-Previous-Density-20261216. Simulator left closed.
