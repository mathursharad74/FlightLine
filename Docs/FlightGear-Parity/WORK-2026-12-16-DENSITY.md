# Scenery density within measured frame limits

User requests maximum scenery density without frame-rate loss. Work slice WORLD-08/WORLD-12; retain mapped source locations, finite measured ground, baseline core detail, controls/VR/weather and current town package. No fake houses or new source coverage claims.

Baseline currently retains every mapped house within ~5km, then removes most small buildings until14km. Investigate low-cost instanced distant house proxies and larger bounded instance batches to fill these gaps. Preserve exact nearby footprints/courtyards. An adaptive optional ring should grow in small steps only after a baseline frame-time calibration, retreat under load, and recalibrate on desktop/stereo changes. Baseline detail may not be reduced. Do not change resolution, shadows, textures or unrelated user settings to mask density cost.

Acceptance: fresh monolithic packaged candidate (existing cooked art and source data unchanged), native boundary/controller/proxy tests, actual reviewed dense-town captures, paired moving Boston/NewYork/suburban flights. Compare median/p95/p99 (aim <=5% median/p95 and <=10%p99), retain failures, no >50ms wall frames after10s. Verify actual additional buildings and report density level/rollbacks, not just FPS. VR uses conservative cadence ceiling; current physical Quest/joystick review remains separate. Keep previous build until acceptance, copy/hash preferences before promotion. Laptop power/temperature/background variability from prior work must be recorded rather than blamed on code without evidence.

Visual comparison holds observed accepted levels2(Boston) and1(NewYork), plus level0Boston reference, to avoid changing automatic generations between screenshot and report. This isolates actual renderer appearance; all performance acceptance uses default automatic density in real moving flights, not the fixed screenshot settings.



## Adaptive scenery density release


No extra setup is needed. The simulator measures frame-time headroom and adds mapped distant houses in stages, up to an approximately14km ring where capacity permits. It reduces optional detail under load and can recover after sustained spare capacity returns. Original nearby building detail remains; no invented town grids are added.

Small distant buildings use cheaper instanced shapes. Nearby mapped polygons and courtyards stay intact. Instance uploads remain bounded; resolution, textures, shadows and other saved graphics preferences are unchanged. The actual density varies with the view, location, loading and available hardware capacity. VR uses a conservative separate ceiling and resets its calibration on stereo changes.

Three paired100second moving desktop flights passed the declared5percent median/p95 and10percent p99 tolerances, with no frames over50ms after the first10seconds. This is measured desktop performance, not a universal zero-cost guarantee or a new physical Quest3S certification.

Boston: peak parts 93,863 -> 183,642; median 20.61 -> 20.77ms; p95 23.06 -> 23.27ms; max 34.59ms

NewYork: peak parts 222,938 -> 285,483; median 17.82 -> 17.97ms; p95 19.71 -> 19.98ms; max 25.05ms

4941935: peak parts 79,429 -> 126,961; median 21.38 -> 21.71ms; p95 23.99 -> 24.51ms; max 35.96ms

Full evidence: DENSITY-RELEASE.json and Saved/Validation/Density-20261216/release.json. Source scenery remains15,394,724mapped building parts; the change displays more of them economically. Generic facades, source omissions, distant simplified shapes and previous geographic limitations remain. Joystick calibration, session and graphics preferences are preserved. Previous build: WindowsBuild-VR-Previous-Density-20261216. Simulator left closed.
