# Asset migration

Run `Tools/Stage-Assets.ps1` to copy raw imagery, geographic JSON, Poly Haven scans and photographed sky to `SourceAssets`, recording SHA256 and checking all aerial references and PBR/sky download hashes. Original Godot import sidecars and manual scans are excluded. FDM staging is separate.

After enabling PythonScriptPlugin and EditorScriptingUtilities, run `py "<absolute-project-path>/Tools/import_assets.py"` in Unreal's Python console. It imports textures to `/Game/Flightline/Aerial`, `/Pbr` and `/Sky`, saves them and writes `Saved/Flightline-asset-import.json`. Normal maps use linear sampling, normal compression and green-channel inversion for the retained OpenGL source; roughness is linear. Re-running replaces only these named assets. JSON remains geographic input for scene generation, not a mesh import.

Source rights: Poly Haven PBR/HDR are CC0 with author/download/hash records retained in `SourceAssets/pbr` and `sky`. MassGIS imagery and City of Boston footprints retain attribution from the existing project; the staging manifest does not independently grant rights. Reference aircraft manual scans are not staged. No additional internet imagery is downloaded by these scripts.

API references: [AssetImportTask](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/AssetImportTask?application_version=5.7), [Epic Python import example](https://github.com/EpicGames/PythonSamples/blob/main/scripts/ImportExport/Asset_Import_task.py), [Texture properties](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/Texture?application_version=5.5).

Staging and source validation can run without Unreal. Texture import, materials, lighting, gauge visuals and scene rendering require installed Unreal and remain unvalidated until executed there.

The import script creates `/Game/Flightline/Maps/Logan` as an empty bootstrap level if absent. Subsequent authored maps are preserved. The configured native GameMode supplies initial runway and lighting at runtime. Run the bootstrap from a fresh editor session without unsaved level changes; creating the level switches the active editor world. [LevelEditorSubsystem API](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/LevelEditorSubsystem?application_version=5.5).
