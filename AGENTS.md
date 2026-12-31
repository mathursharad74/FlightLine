# Flightline authoring repository

Read `Docs/FlightGear-Parity/START-HERE.md`, `STATUS.json` and the relevant
specification before editing. Apply the portable workflow in
`Tools/Scenery/SKILL.md`. Current work is an F-16-inspired Unreal/C++ simulator;
historical Cessna documentation is retained as history, not the current aircraft.

Preserve local Saved, joystick calibration and player settings. Do not copy
another PC's calibration or credentials. Do not add generated builds, scenery
archives or private runtime settings to Git. `.gitignore` intentionally excludes
large local data directories beside this source tree. Bulk data and prepared
scenery remain on the storage host; see the source repository specification.

Detect the local Unreal/toolchain/project paths; legacy scripts contain historical
absolute paths. gamePC development uses local source/build/runtime and separate
authenticated storage/backup. Do not reinstall the player installer after every
edit. Editor success is not packaged VR acceptance; validate affected behavior
and retain honest hardware-test limits. Do not overwrite a running executable.

Do not weaken Windows execution policy or firewall settings. Host activation
scripts require Windows administrator consent and verified scoped settings.
Keep backup/restore versioned and non-destructive. Secrets and GitHub tokens
belong in the OS credential store, never source files or logs.
