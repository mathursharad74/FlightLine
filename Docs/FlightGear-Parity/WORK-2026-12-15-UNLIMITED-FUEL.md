# Unlimited fuel

User requests unlimited fuel by default. Use native solver fuel-freeze on each aircraft reset, retain finite tank mass/CG and engine thrust response. Verify actual engine fuel demand with unchanged tank contents under sustained afterburner, reset persistence and packaged portable-backend transport. No control/graphics change or Unreal recook needed for staged loose backend script. Preserve previous backend as rollback and saved controls.

Enabled default in source and actual installed loose backend. Seven source and seven packaged solver checks passed:60s afterburner,600s stable trimmed flight, both reset modes, limited-fuel comparison and0.4lb reserve sustaining24,102lb thrust for20s without depletion. Packaged process/loopback transport8/8 and fighter dynamics regressions passed. Native executable unchanged; backend hash/release/rollback recorded in Saved/Validation/UnlimitedFuel-20261215. Existing calibration/settings untouched.
